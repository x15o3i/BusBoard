"""Database functionality for BusBoard with Neon DB (PostgreSQL) and SQLite dual support."""

import sqlite3
from datetime import datetime, timedelta
import config

try:
    import psycopg2
    HAS_PSYCOPG2 = True
except ImportError:
    HAS_PSYCOPG2 = False


def get_connection():
    """Return database connection and a boolean flag indicating if PostgreSQL is used."""
    db_url = config.DATABASE_URL
    if db_url and db_url.strip():
        db_url_str = db_url.strip().strip("'\"")
        if db_url_str.startswith("postgres://") or db_url_str.startswith("postgresql://"):
            if not HAS_PSYCOPG2:
                raise ImportError("psycopg2 is required to connect to PostgreSQL / Neon DB. Install with `pip install psycopg2-binary`.")
            # Standardize scheme for psycopg2 if needed
            if db_url_str.startswith("postgres://"):
                db_url_str = "postgresql://" + db_url_str[len("postgres://"):]

            # Remove unsupported channel_binding parameter if present (Neon default URL query param)
            from urllib.parse import urlparse, urlunparse
            parsed = urlparse(db_url_str)
            if "channel_binding=" in parsed.query:
                qs = [p for p in parsed.query.split("&") if not p.startswith("channel_binding=")]
                db_url_str = urlunparse(parsed._replace(query="&".join(qs)))

            try:
                conn = psycopg2.connect(db_url_str, connect_timeout=5)
                return conn, True
            except Exception as e:
                print(f"Warning: PostgreSQL connection failed ({e}). Falling back to SQLite.")
                conn = sqlite3.connect("busboard.db")
                return conn, False

    conn = sqlite3.connect("busboard.db")
    return conn, False


def _execute(cursor, query, params=(), is_pg=False):
    """Execute a single query, translating ? to %s for PostgreSQL."""
    if is_pg:
        query = query.replace("?", "%s")
    cursor.execute(query, params)
    return cursor


def _executemany(cursor, query, seq_of_params, is_pg=False):
    """Execute a batch query, translating ? to %s for PostgreSQL."""
    if is_pg:
        query = query.replace("?", "%s")
    cursor.executemany(query, seq_of_params)
    return cursor


def init_db():
    conn, is_pg = get_connection()
    cursor = conn.cursor()

    if is_pg:
        _execute(cursor, '''
            CREATE TABLE IF NOT EXISTS routes (
                id SERIAL PRIMARY KEY,
                stop_name VARCHAR(100) NOT NULL,
                route VARCHAR(100) NOT NULL,
                order_index INTEGER NOT NULL,
                minutes_from_start INTEGER NOT NULL
            )
        ''', is_pg=is_pg)

        _execute(cursor, '''
            CREATE TABLE IF NOT EXISTS reports (
                id SERIAL PRIMARY KEY,
                sender VARCHAR(100) NOT NULL,
                from_stop VARCHAR(100) NOT NULL,
                to_stop VARCHAR(100) NOT NULL,
                route VARCHAR(100) NOT NULL,
                travel_minutes INTEGER,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''', is_pg=is_pg)

        _execute(cursor, '''
            CREATE TABLE IF NOT EXISTS waitlist (
                id SERIAL PRIMARY KEY,
                name VARCHAR(255),
                contact VARCHAR(255) NOT NULL,
                email VARCHAR(255),
                source VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''', is_pg=is_pg)

        _execute(cursor, '''
            CREATE TABLE IF NOT EXISTS users (
                sender VARCHAR(100) PRIMARY KEY,
                first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''', is_pg=is_pg)

        _execute(cursor, """
            SELECT column_name FROM information_schema.columns 
            WHERE table_name = 'waitlist' AND column_name = 'email'
        """, is_pg=is_pg)
        if not cursor.fetchone():
            _execute(cursor, "ALTER TABLE waitlist ADD COLUMN email VARCHAR(255)", is_pg=is_pg)
    else:
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS routes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stop_name TEXT NOT NULL,
                route TEXT NOT NULL,
                order_index INTEGER NOT NULL,
                minutes_from_start INTEGER NOT NULL
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender TEXT NOT NULL,
                from_stop TEXT NOT NULL,
                to_stop TEXT NOT NULL,
                route TEXT NOT NULL,
                travel_minutes INTEGER,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS waitlist (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                contact TEXT NOT NULL,
                email TEXT,
                source TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                sender TEXT PRIMARY KEY,
                first_seen DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute("PRAGMA table_info(waitlist)")
        columns = [row[1] for row in cursor.fetchall()]
        if "email" not in columns:
            cursor.execute("ALTER TABLE waitlist ADD COLUMN email TEXT")

    conn.commit()
    conn.close()


def seed_routes():
    conn, is_pg = get_connection()
    cursor = conn.cursor()

    _execute(cursor, "SELECT COUNT(*) FROM routes", is_pg=is_pg)
    row = cursor.fetchone()
    if row and row[0] > 0:
        conn.close()
        return

    stops = [
        ("Ojuelegba", "CMS", 0, 0),
        ("National Theatre", "CMS", 1, 9),
        ("Costain", "CMS", 2, 9),
        ("Iddo", "CMS", 3, 11),
        ("CMS", "CMS", 4, 13),
    ]

    _executemany(
        cursor,
        "INSERT INTO routes (stop_name, route, order_index, minutes_from_start) VALUES (?, ?, ?, ?)",
        stops,
        is_pg=is_pg
    )

    conn.commit()
    conn.close()


def log_report(sender, from_stop, to_stop, route, travel_minutes=None):
    conn, is_pg = get_connection()
    cursor = conn.cursor()
    _execute(
        cursor,
        "INSERT INTO reports (sender, from_stop, to_stop, route, travel_minutes) VALUES (?, ?, ?, ?, ?)",
        (sender, from_stop, to_stop, route, travel_minutes),
        is_pg=is_pg
    )
    conn.commit()
    conn.close()


def add_waitlist_entry(name, contact, email=None, source="landing"):
    clean_name = name.strip() if name else None
    clean_contact = contact.strip() if contact else None
    clean_email = email.strip() if email else None
    clean_source = source.strip() if source else "landing"

    if not clean_contact:
        return False

    conn, is_pg = get_connection()
    cursor = conn.cursor()
    _execute(
        cursor,
        "INSERT INTO waitlist (name, contact, email, source) VALUES (?, ?, ?, ?)",
        (clean_name, clean_contact, clean_email, clean_source),
        is_pg=is_pg
    )
    conn.commit()
    conn.close()
    return True


def get_waitlist_entries(limit=200):
    conn, is_pg = get_connection()
    cursor = conn.cursor()
    _execute(cursor, '''
        SELECT name, contact, email, source, created_at
        FROM waitlist
        ORDER BY created_at DESC
        LIMIT ?
    ''', (limit,), is_pg=is_pg)
    results = cursor.fetchall()
    conn.close()
    return results


def get_recent_reports(route):
    conn, is_pg = get_connection()
    cursor = conn.cursor()

    fifteen_mins_ago = datetime.utcnow() - timedelta(minutes=15)

    _execute(cursor, '''
        SELECT r.from_stop, r.timestamp, r.travel_minutes, s.minutes_from_start
        FROM reports r
        JOIN routes s ON s.stop_name = r.from_stop AND s.route = r.route
        WHERE r.route = ?
        AND r.timestamp >= ?
        ORDER BY r.timestamp DESC
    ''', (route, fifteen_mins_ago), is_pg=is_pg)

    results = cursor.fetchall()
    conn.close()
    return results


def get_stop_minutes(stop_name, route):
    conn, is_pg = get_connection()
    cursor = conn.cursor()
    _execute(
        cursor,
        "SELECT minutes_from_start FROM routes WHERE stop_name = ? AND route = ?",
        (stop_name, route),
        is_pg=is_pg
    )
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else None


def get_stop_order(stop_name, route):
    conn, is_pg = get_connection()
    cursor = conn.cursor()
    _execute(
        cursor,
        "SELECT order_index FROM routes WHERE stop_name = ? AND route = ?",
        (stop_name, route),
        is_pg=is_pg
    )
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else None


def get_all_reports(limit=50):
    conn, is_pg = get_connection()
    cursor = conn.cursor()
    _execute(cursor, '''
        SELECT sender, from_stop, to_stop, route, travel_minutes, timestamp
        FROM reports
        ORDER BY timestamp DESC
        LIMIT ?
    ''', (limit,), is_pg=is_pg)
    results = cursor.fetchall()
    conn.close()
    return results


def get_stats():
    conn, is_pg = get_connection()
    cursor = conn.cursor()

    _execute(cursor, "SELECT COUNT(*) FROM reports", is_pg=is_pg)
    total_reports = cursor.fetchone()[0]

    one_hour_ago = datetime.utcnow() - timedelta(hours=1)
    _execute(cursor, '''
        SELECT COUNT(*) FROM reports
        WHERE timestamp >= ?
    ''', (one_hour_ago,), is_pg=is_pg)
    last_hour = cursor.fetchone()[0]

    _execute(cursor, '''
        SELECT route, COUNT(*) as count
        FROM reports
        GROUP BY route
        ORDER BY count DESC
        LIMIT 1
    ''', is_pg=is_pg)
    busiest = cursor.fetchone()

    _execute(cursor, '''
        SELECT COUNT(DISTINCT sender) FROM reports
    ''', is_pg=is_pg)
    unique_users = cursor.fetchone()[0]

    conn.close()
    return {
        "total_reports": total_reports,
        "last_hour": last_hour,
        "busiest_route": busiest[0] if busiest else "N/A",
        "unique_users": unique_users
    }


def get_distinct_routes():
    conn, is_pg = get_connection()
    cursor = conn.cursor()
    _execute(cursor, "SELECT DISTINCT route FROM routes", is_pg=is_pg)
    results = [r[0] for r in cursor.fetchall()]
    conn.close()
    return results


def get_all_routes():
    conn, is_pg = get_connection()
    cursor = conn.cursor()
    _execute(cursor, '''
        SELECT stop_name, route, order_index
        FROM routes
        ORDER BY route, order_index
    ''', is_pg=is_pg)
    results = cursor.fetchall()
    conn.close()
    return results


def get_recent_user_report(sender):
    conn, is_pg = get_connection()
    cursor = conn.cursor()
    ten_mins_ago = datetime.utcnow() - timedelta(minutes=10)
    _execute(cursor, '''
        SELECT timestamp FROM reports
        WHERE sender = ?
        AND timestamp >= ?
        ORDER BY timestamp DESC
        LIMIT 1
    ''', (sender, ten_mins_ago), is_pg=is_pg)
    result = cursor.fetchone()
    conn.close()
    return result


def get_next_stop(stop_name, route):
    conn, is_pg = get_connection()
    cursor = conn.cursor()

    _execute(
        cursor,
        "SELECT order_index FROM routes WHERE stop_name = ? AND route = ?",
        (stop_name, route),
        is_pg=is_pg
    )
    result = cursor.fetchone()

    if not result:
        conn.close()
        return None, None

    current_order = result[0]

    _execute(
        cursor,
        "SELECT stop_name, minutes_from_start FROM routes WHERE route = ? AND order_index = ?",
        (route, current_order + 1),
        is_pg=is_pg
    )
    next_result = cursor.fetchone()

    if not next_result:
        conn.close()
        return None, None

    next_stop_name = next_result[0]
    next_mins = next_result[1]

    _execute(
        cursor,
        "SELECT minutes_from_start FROM routes WHERE stop_name = ? AND route = ?",
        (stop_name, route),
        is_pg=is_pg
    )
    current_mins = cursor.fetchone()[0]

    conn.close()
    return next_stop_name, next_mins - current_mins


def get_all_stop_names():
    conn, is_pg = get_connection()
    cursor = conn.cursor()
    _execute(cursor, "SELECT DISTINCT stop_name FROM routes", is_pg=is_pg)
    results = [row[0] for row in cursor.fetchall()]
    conn.close()
    return results


def has_seen_user(sender):
    """Return True if this sender has contacted the bot before."""
    conn, is_pg = get_connection()
    cursor = conn.cursor()
    _execute(
        cursor,
        "SELECT 1 FROM users WHERE sender = ? LIMIT 1",
        (sender,),
        is_pg=is_pg
    )
    result = cursor.fetchone()
    conn.close()
    return result is not None


def mark_user_seen(sender):
    """Record this sender in the users table so they are not treated as a first-time user again."""
    conn, is_pg = get_connection()
    cursor = conn.cursor()
    try:
        if is_pg:
            _execute(
                cursor,
                "INSERT INTO users (sender) VALUES (?) ON CONFLICT (sender) DO NOTHING",
                (sender,),
                is_pg=is_pg
            )
        else:
            _execute(
                cursor,
                "INSERT OR IGNORE INTO users (sender) VALUES (?)",
                (sender,),
                is_pg=is_pg
            )
        conn.commit()
    except Exception as e:
        print(f"Error marking user {sender} as seen: {e}")
    finally:
        conn.close()


def is_new_user(sender):
    """Return True if this sender has never submitted a report before."""
    conn, is_pg = get_connection()
    cursor = conn.cursor()
    _execute(
        cursor,
        "SELECT 1 FROM reports WHERE sender = ? LIMIT 1",
        (sender,),
        is_pg=is_pg
    )
    result = cursor.fetchone()
    conn.close()
    return result is None


def delete_user_data(sender):
    """Delete all reports and user records for this sender. Returns the number of rows deleted."""
    conn, is_pg = get_connection()
    cursor = conn.cursor()
    _execute(
        cursor,
        "DELETE FROM reports WHERE sender = ?",
        (sender,),
        is_pg=is_pg
    )
    deleted = cursor.rowcount
    _execute(
        cursor,
        "DELETE FROM users WHERE sender = ?",
        (sender,),
        is_pg=is_pg
    )
    conn.commit()
    conn.close()
    return deleted