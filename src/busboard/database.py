"""PostgreSQL / Neon DB database layer for BusBoard."""

import os
import threading
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
from urllib.parse import urlparse, urlunparse
import psycopg2
from psycopg2 import pool, extensions

try:
    from . import config
except ImportError:
    import config


import sqlite3
import re

class SQLiteCursorWrapper:
    def __init__(self, cursor):
        self._cursor = cursor
        self._last_id = None

    def execute(self, query, params=None):
        q = query
        # Adapt SQL syntax for SQLite
        q = re.sub(r'(?<!%)(%s)', '?', q)
        q = q.replace('%%', '%')
        q = q.replace('SERIAL PRIMARY KEY', 'INTEGER PRIMARY KEY AUTOINCREMENT')
        q = q.replace('TIMESTAMP DEFAULT CURRENT_TIMESTAMP', 'DATETIME DEFAULT CURRENT_TIMESTAMP')
        q = q.replace('ON CONFLICT (sender) DO NOTHING', '')
        q = q.replace('ILIKE', 'LIKE')

        # Handle information_schema query in init_db
        if 'information_schema.columns' in q:
            self._cursor.execute("PRAGMA table_info(waitlist)")
            cols = [row[1] for row in self._cursor.fetchall()]
            if 'email' in cols:
                self._fake_row = ('email',)
            else:
                self._fake_row = None
            return self

        # Handle RETURNING id
        if 'RETURNING id' in q:
            q = q.replace('RETURNING id', '')
            if params is not None:
                self._cursor.execute(q, params)
            else:
                self._cursor.execute(q)
            self._last_id = self._cursor.lastrowid
            return self

        if params is not None:
            return self._cursor.execute(q, params)
        return self._cursor.execute(q)

    def executemany(self, query, seq_of_params):
        q = re.sub(r'(?<!%)(%s)', '?', query)
        q = q.replace('%%', '%')
        return self._cursor.executemany(q, seq_of_params)

    def fetchone(self):
        if hasattr(self, '_fake_row'):
            r = self._fake_row
            del self._fake_row
            return r
        if self._last_id is not None:
            lid = self._last_id
            self._last_id = None
            return (lid,)
        return self._cursor.fetchone()

    def fetchall(self):
        return self._cursor.fetchall()

    def close(self):
        return self._cursor.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    @property
    def rowcount(self):
        return self._cursor.rowcount


class SQLiteConnectionWrapper:
    def __init__(self, conn):
        self._conn = conn

    def cursor(self):
        return SQLiteCursorWrapper(self._conn.cursor())

    def commit(self):
        return self._conn.commit()

    def rollback(self):
        return self._conn.rollback()

    def close(self):
        return self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.rollback()
        self.close()


class PooledConnectionWrapper:
    """Wraps a connection checked out from ThreadedConnectionPool.
    Calling close() returns connection to pool instead of disconnecting."""
    def __init__(self, conn, pool_instance):
        self._conn = conn
        self._pool = pool_instance
        self._closed = False

    def cursor(self, *args, **kwargs):
        return self._conn.cursor(*args, **kwargs)

    def commit(self):
        return self._conn.commit()

    def rollback(self):
        return self._conn.rollback()

    def close(self):
        if not self._closed:
            self._closed = True
            if self._pool is not None:
                try:
                    if not self._conn.closed and self._conn.status != extensions.STATUS_READY:
                        self._conn.rollback()
                except Exception:
                    pass
                try:
                    if self._conn.closed:
                        self._pool.putconn(self._conn, close=True)
                    else:
                        self._pool.putconn(self._conn)
                except Exception:
                    pass
            else:
                try:
                    self._conn.close()
                except Exception:
                    pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            try:
                self.rollback()
            except Exception:
                pass
        self.close()


_db_pool = None
_db_pool_lock = threading.Lock()
_fallback_logged = False


def _clean_db_url(raw_url):
    """Normalize and sanitize database URL string for psycopg2."""
    if not raw_url or not raw_url.strip():
        return None
    url_str = raw_url.strip().strip("'\"")
    if url_str.startswith("postgres://"):
        url_str = "postgresql://" + url_str[len("postgres://"):]
    parsed = urlparse(url_str)
    if "channel_binding=" in parsed.query:
        qs = [p for p in parsed.query.split("&") if not p.startswith("channel_binding=")]
        url_str = urlunparse(parsed._replace(query="&".join(qs)))
    return url_str


def get_pool():
    """Return the global ThreadedConnectionPool instance, or None if unavailable."""
    global _db_pool, _fallback_logged
    if _db_pool is not None:
        return _db_pool

    with _db_pool_lock:
        if _db_pool is not None:
            return _db_pool

        clean_url = _clean_db_url(config.DATABASE_URL)
        if not clean_url:
            return None

        try:
            _db_pool = pool.ThreadedConnectionPool(
                minconn=2,
                maxconn=10,
                dsn=clean_url,
                connect_timeout=5
            )
            return _db_pool
        except Exception as e:
            if not _fallback_logged:
                print(f"[Notice] PostgreSQL pool initialization failed ({e}). Using local SQLite database.")
                _fallback_logged = True
            return None


def close_pool():
    """Close all connections in the pool and reset."""
    global _db_pool
    with _db_pool_lock:
        if _db_pool is not None:
            try:
                _db_pool.closeall()
            except Exception:
                pass
            _db_pool = None


def get_connection():
    """Return a pooled PostgreSQL connection wrapper or SQLite connection wrapper as fallback."""
    global _fallback_logged
    p = get_pool()
    if p is not None:
        try:
            conn = p.getconn()
            if conn.closed:
                p.putconn(conn, close=True)
                conn = p.getconn()
            return PooledConnectionWrapper(conn, p)
        except Exception as e:
            if not _fallback_logged:
                print(f"[Notice] Checkout from connection pool failed ({e}). Using local SQLite database.")
                _fallback_logged = True
            return SQLiteConnectionWrapper(sqlite3.connect("busboard.db"))

    return SQLiteConnectionWrapper(sqlite3.connect("busboard.db"))


@contextmanager
def get_db_connection():
    """Context manager for obtaining a database connection (pooled or SQLite)."""
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def get_db_cursor(commit=False):
    """Context manager for obtaining a database cursor with optional auto-commit."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        try:
            yield cursor
            if commit:
                conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()


def init_db():
    """Initialize required PostgreSQL tables and schemas (or SQLite tables)."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS routes (
            id SERIAL PRIMARY KEY,
            stop_name VARCHAR(100) NOT NULL,
            route VARCHAR(100) NOT NULL,
            order_index INTEGER NOT NULL,
            minutes_from_start INTEGER NOT NULL
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reports (
            id SERIAL PRIMARY KEY,
            sender VARCHAR(100) NOT NULL,
            from_stop VARCHAR(100) NOT NULL,
            to_stop VARCHAR(100) NOT NULL,
            route VARCHAR(100) NOT NULL,
            travel_minutes INTEGER,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS waitlist (
            id SERIAL PRIMARY KEY,
            name VARCHAR(255),
            contact VARCHAR(255) NOT NULL,
            email VARCHAR(255),
            source VARCHAR(100),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            sender VARCHAR(100) PRIMARY KEY,
            first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS message_logs (
            id SERIAL PRIMARY KEY,
            sender VARCHAR(100) NOT NULL,
            message_text TEXT,
            intent VARCHAR(50) DEFAULT 'unrecognized',
            reply_text TEXT,
            status VARCHAR(50) DEFAULT 'success',
            meta_message_id VARCHAR(255),
            raw_payload TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    try:
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_message_logs_created_at ON message_logs(created_at DESC)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_message_logs_sender ON message_logs(sender)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_message_logs_intent ON message_logs(intent)')
    except Exception:
        pass

    # Ensure email column exists on waitlist
    cursor.execute("""
        SELECT column_name FROM information_schema.columns 
        WHERE table_name = 'waitlist' AND column_name = 'email'
    """)
    if not cursor.fetchone():
        try:
            cursor.execute("ALTER TABLE waitlist ADD COLUMN email VARCHAR(255)")
        except Exception:
            pass

    conn.commit()
    cursor.close()
    conn.close()


def seed_routes():
    """Seed initial routes if table is empty."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM routes")
    row = cursor.fetchone()
    if row and row[0] > 0:
        cursor.close()
        conn.close()
        return

    stops = [
        ("Ojuelegba", "CMS", 0, 0),
        ("National Theatre", "CMS", 1, 9),
        ("Costain", "CMS", 2, 9),
        ("Iddo", "CMS", 3, 11),
        ("CMS", "CMS", 4, 13),
    ]

    cursor.executemany(
        "INSERT INTO routes (stop_name, route, order_index, minutes_from_start) VALUES (%s, %s, %s, %s)",
        stops
    )

    conn.commit()
    cursor.close()
    conn.close()


def log_report(sender, from_stop, to_stop, route, travel_minutes=None):
    """Log a user's boarding report."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO reports (sender, from_stop, to_stop, route, travel_minutes) VALUES (%s, %s, %s, %s, %s)",
        (sender, from_stop, to_stop, route, travel_minutes)
    )
    conn.commit()
    cursor.close()
    conn.close()


def add_waitlist_entry(name, contact, email=None, source="landing"):
    """Record an early access waitlist signup."""
    clean_name = name.strip() if name else None
    clean_contact = contact.strip() if contact else None
    clean_email = email.strip() if email else None
    clean_source = source.strip() if source else "landing"

    if not clean_contact:
        return False

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO waitlist (name, contact, email, source) VALUES (%s, %s, %s, %s)",
        (clean_name, clean_contact, clean_email, clean_source)
    )
    conn.commit()
    cursor.close()
    conn.close()
    return True


def get_waitlist_entries(limit=200):
    """Retrieve waitlist signups ordered by signup time, including entry ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, name, contact, email, source, created_at
        FROM waitlist
        ORDER BY created_at DESC
        LIMIT %s
    ''', (limit,))
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return results


def delete_waitlist_entry(entry_id):
    """Delete a waitlist entry by ID. Returns True if deleted, False otherwise."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM waitlist WHERE id = %s", (entry_id,))
    deleted = cursor.rowcount > 0
    conn.commit()
    cursor.close()
    conn.close()
    return deleted


def get_recent_reports(route):
    """Retrieve bus reports for a route within the last 15 minutes."""
    conn = get_connection()
    cursor = conn.cursor()

    fifteen_mins_ago = datetime.now(timezone.utc) - timedelta(minutes=15)

    cursor.execute('''
        SELECT r.from_stop, r.timestamp, r.travel_minutes, s.minutes_from_start
        FROM reports r
        JOIN routes s ON LOWER(s.stop_name) = LOWER(r.from_stop) AND s.route = r.route
        WHERE r.route = %s
        AND r.timestamp >= %s
        ORDER BY r.timestamp DESC
    ''', (route, fifteen_mins_ago))

    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return results


def get_stop_minutes(stop_name, route):
    """Get cumulative drive minutes from route start for a given stop."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT minutes_from_start FROM routes WHERE LOWER(stop_name) = LOWER(%s) AND route = %s",
        (stop_name, route)
    )
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return result[0] if result else None


def get_stop_order(stop_name, route):
    """Get stop sequence index along a route."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT order_index FROM routes WHERE LOWER(stop_name) = LOWER(%s) AND route = %s",
        (stop_name, route)
    )
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return result[0] if result else None


def get_all_reports(limit=50):
    """Get recent reports across all routes for admin dashboard."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT sender, from_stop, to_stop, route, travel_minutes, timestamp
        FROM reports
        ORDER BY timestamp DESC
        LIMIT %s
    ''', (limit,))
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return results


def get_stats():
    """Calculate dashboard statistics."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM reports")
    total_reports = cursor.fetchone()[0]

    one_hour_ago = datetime.now(timezone.utc) - timedelta(hours=1)
    cursor.execute('''
        SELECT COUNT(*) FROM reports
        WHERE timestamp >= %s
    ''', (one_hour_ago,))
    last_hour = cursor.fetchone()[0]

    cursor.execute('''
        SELECT route, COUNT(*) as count
        FROM reports
        GROUP BY route
        ORDER BY count DESC
        LIMIT 1
    ''')
    busiest = cursor.fetchone()

    cursor.execute('''
        SELECT COUNT(DISTINCT sender) FROM (
            SELECT sender FROM users
            UNION
            SELECT sender FROM reports
            UNION
            SELECT sender FROM message_logs
        ) sub
        WHERE sender IS NOT NULL AND sender != ''
    ''')
    total_users = cursor.fetchone()[0]

    cursor.close()
    conn.close()
    return {
        "total_reports": total_reports,
        "last_hour": last_hour,
        "busiest_route": busiest[0] if busiest else "N/A",
        "unique_users": total_users,
        "total_users": total_users
    }


def get_distinct_routes():
    """Get unique route identifiers."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT route FROM routes")
    results = [r[0] for r in cursor.fetchall()]
    cursor.close()
    conn.close()
    return results


def get_all_routes():
    """Get all routes and stops ordered by route and index."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT stop_name, route, order_index
        FROM routes
        ORDER BY route, order_index
    ''')
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return results


def get_recent_user_report(sender):
    """Get the most recent report from a sender within 10 minutes."""
    conn = get_connection()
    cursor = conn.cursor()
    ten_mins_ago = datetime.now(timezone.utc) - timedelta(minutes=10)
    cursor.execute('''
        SELECT timestamp FROM reports
        WHERE sender = %s
        AND timestamp >= %s
        ORDER BY timestamp DESC
        LIMIT 1
    ''', (sender, ten_mins_ago))
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return result


def get_next_stop(stop_name, route):
    """Retrieve the next consecutive stop and minutes to it along the route."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT order_index FROM routes WHERE LOWER(stop_name) = LOWER(%s) AND route = %s",
        (stop_name, route)
    )
    result = cursor.fetchone()

    if not result:
        cursor.close()
        conn.close()
        return None, None

    current_order = result[0]

    cursor.execute(
        "SELECT stop_name, minutes_from_start FROM routes WHERE route = %s AND order_index = %s",
        (route, current_order + 1)
    )
    next_result = cursor.fetchone()

    if not next_result:
        cursor.close()
        conn.close()
        return None, None

    next_stop_name = next_result[0]
    next_mins = next_result[1]

    cursor.execute(
        "SELECT minutes_from_start FROM routes WHERE LOWER(stop_name) = LOWER(%s) AND route = %s",
        (stop_name, route)
    )
    current_mins = cursor.fetchone()[0]

    cursor.close()
    conn.close()
    return next_stop_name, next_mins - current_mins


def get_all_stop_names():
    """Retrieve distinct stop names across all routes."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT stop_name FROM routes")
    results = [row[0] for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return results


def has_seen_user(sender):
    """Return True if this sender has contacted the bot before."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT 1 FROM users WHERE sender = %s LIMIT 1",
        (sender,)
    )
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return result is not None


def mark_user_seen(sender):
    """Record this sender in the users table so they are not treated as first-time again."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (sender) VALUES (%s) ON CONFLICT (sender) DO NOTHING",
            (sender,)
        )
        conn.commit()
    except Exception as e:
        print(f"Error marking user {sender} as seen: {e}")
    finally:
        cursor.close()
        conn.close()


def is_new_user(sender):
    """Return True if this sender has never submitted a report before."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT 1 FROM reports WHERE sender = %s LIMIT 1",
        (sender,)
    )
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return result is None


def delete_user_data(sender):
    """Delete all reports and user records for this sender. Returns the number of rows deleted."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM reports WHERE sender = %s",
        (sender,)
    )
    deleted = cursor.rowcount
    cursor.execute(
        "DELETE FROM users WHERE sender = %s",
        (sender,)
    )
    conn.commit()
    cursor.close()
    conn.close()
    return deleted


def log_message_request(sender, message_text, intent='unrecognized', reply_text='', status='success', meta_message_id=None, raw_payload=None):
    """Log an incoming WhatsApp message request and its corresponding reply."""
    conn = get_connection()
    cursor = conn.cursor()
    log_id = None
    try:
        cursor.execute(
            """
            INSERT INTO message_logs (sender, message_text, intent, reply_text, status, meta_message_id, raw_payload)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (sender, message_text, intent, reply_text, status, meta_message_id, raw_payload)
        )
        row = cursor.fetchone()
        if row:
            log_id = row[0]
        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"Error logging message request: {e}")
    finally:
        cursor.close()
        conn.close()
    return log_id


def get_message_logs(limit=100, offset=0, intent_filter=None, search=None):
    """Fetch message logs with optional intent filter and search term."""
    conn = get_connection()
    cursor = conn.cursor()
    query = """
        SELECT id, sender, message_text, intent, reply_text, status, meta_message_id, raw_payload, created_at
        FROM message_logs
    """
    params = []
    conditions = []
    if intent_filter and intent_filter.strip().lower() != 'all':
        conditions.append("LOWER(intent) = LOWER(%s)")
        params.append(intent_filter.strip())
    if search and search.strip():
        conditions.append("(sender ILIKE %s OR message_text ILIKE %s OR reply_text ILIKE %s)")
        search_pattern = f"%{search.strip()}%"
        params.extend([search_pattern, search_pattern, search_pattern])

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY created_at DESC LIMIT %s OFFSET %s"
    params.extend([limit, offset])

    cursor.execute(query, tuple(params))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


def get_message_logs_stats():
    """Return summary statistics for WhatsApp message logs."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM message_logs")
    total_messages = cursor.fetchone()[0]

    one_hour_ago = datetime.now(timezone.utc) - timedelta(hours=1)
    cursor.execute(
        "SELECT COUNT(*) FROM message_logs WHERE created_at >= %s",
        (one_hour_ago,)
    )
    last_hour = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(DISTINCT sender) FROM message_logs")
    unique_senders = cursor.fetchone()[0]

    cursor.execute("""
        SELECT intent, COUNT(*) as cnt 
        FROM message_logs 
        GROUP BY intent 
        ORDER BY cnt DESC 
        LIMIT 1
    """)
    top_intent_row = cursor.fetchone()
    top_intent = top_intent_row[0] if top_intent_row else "None"

    # Breakdown by intent
    cursor.execute("""
        SELECT intent, COUNT(*) 
        FROM message_logs 
        GROUP BY intent 
        ORDER BY COUNT(*) DESC
    """)
    intent_breakdown = dict(cursor.fetchall())

    cursor.close()
    conn.close()
    return {
        "total_messages": total_messages,
        "last_hour": last_hour,
        "unique_senders": unique_senders,
        "top_intent": top_intent,
        "intent_breakdown": intent_breakdown
    }


def delete_message_log(log_id):
    """Delete a single message log by id."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM message_logs WHERE id = %s", (log_id,))
    deleted = cursor.rowcount
    conn.commit()
    cursor.close()
    conn.close()
    return deleted > 0


def get_all_message_logs_csv():
    """Retrieve all message logs for CSV export."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, sender, message_text, intent, reply_text, status, meta_message_id, created_at
        FROM message_logs
        ORDER BY created_at DESC
    """)
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


def get_broadcast_recipients(window_hours=24):
    """
    Get unique sender phone numbers.
    If window_hours is provided (e.g. 24), returns senders active in the last N hours.
    If window_hours is None, returns all unique senders across users, message_logs, and reports.
    """
    conn = get_connection()
    cursor = conn.cursor()
    if window_hours:
        since = datetime.now(timezone.utc) - timedelta(hours=window_hours)
        cursor.execute("""
            SELECT DISTINCT sender FROM (
                SELECT sender FROM message_logs WHERE created_at >= %s
                UNION
                SELECT sender FROM reports WHERE timestamp >= %s
            ) sub
            WHERE sender IS NOT NULL AND sender != ''
        """, (since, since))
    else:
        cursor.execute("""
            SELECT DISTINCT sender FROM (
                SELECT sender FROM users
                UNION
                SELECT sender FROM message_logs
                UNION
                SELECT sender FROM reports
            ) sub
            WHERE sender IS NOT NULL AND sender != ''
        """)

    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return [r[0] for r in rows if r[0]]


def get_broadcast_stats():
    """Return count of active 24h users and total registered users for broadcast planning."""
    active_24h = len(get_broadcast_recipients(window_hours=24))
    total_users = len(get_broadcast_recipients(window_hours=None))
    return {
        "active_24h": active_24h,
        "total_users": total_users
    }


