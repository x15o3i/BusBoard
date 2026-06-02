"""Database functionality for BusBoard."""

import sqlite3
from datetime import datetime


def init_db():
    conn = sqlite3.connect("busboard.db")
    cursor = conn.cursor()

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

    cursor.execute("PRAGMA table_info(waitlist)")
    columns = [row[1] for row in cursor.fetchall()]
    if "email" not in columns:
        cursor.execute("ALTER TABLE waitlist ADD COLUMN email TEXT")

    conn.commit()
    conn.close()


def seed_routes():
    conn = sqlite3.connect("busboard.db")
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM routes")
    if cursor.fetchone()[0] > 0:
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
        "INSERT INTO routes (stop_name, route, order_index, minutes_from_start) VALUES (?, ?, ?, ?)",
        stops
    )

    conn.commit()
    conn.close()


def log_report(sender, from_stop, to_stop, route, travel_minutes=None):
    conn = sqlite3.connect("busboard.db")
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO reports (sender, from_stop, to_stop, route, travel_minutes) VALUES (?, ?, ?, ?, ?)",
        (sender, from_stop, to_stop, route, travel_minutes)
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

    conn = sqlite3.connect("busboard.db")
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO waitlist (name, contact, email, source) VALUES (?, ?, ?, ?)",
        (clean_name, clean_contact, clean_email, clean_source)
    )
    conn.commit()
    conn.close()
    return True


def get_waitlist_entries(limit=200):
    conn = sqlite3.connect("busboard.db")
    cursor = conn.cursor()
    cursor.execute('''
        SELECT name, contact, email, source, created_at
        FROM waitlist
        ORDER BY created_at DESC
        LIMIT ?
    ''', (limit,))
    results = cursor.fetchall()
    conn.close()
    return results


def get_recent_reports(route):
    conn = sqlite3.connect("busboard.db")
    cursor = conn.cursor()

    cursor.execute('''
        SELECT r.from_stop, r.timestamp, r.travel_minutes, s.minutes_from_start
        FROM reports r
        JOIN routes s ON s.stop_name = r.from_stop AND s.route = r.route
        WHERE r.route = ?
        AND datetime(r.timestamp) >= datetime('now', '-15 minutes')
        ORDER BY r.timestamp DESC
    ''', (route,))

    results = cursor.fetchall()
    conn.close()
    return results


def get_stop_minutes(stop_name, route):
    conn = sqlite3.connect("busboard.db")
    cursor = conn.cursor()
    cursor.execute(
        "SELECT minutes_from_start FROM routes WHERE stop_name = ? AND route = ?",
        (stop_name, route)
    )
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else None


def get_stop_order(stop_name, route):
    conn = sqlite3.connect("busboard.db")
    cursor = conn.cursor()
    cursor.execute(
        "SELECT order_index FROM routes WHERE stop_name = ? AND route = ?",
        (stop_name, route)
    )
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else None

def get_all_reports(limit=50):
    conn = sqlite3.connect("busboard.db")
    cursor = conn.cursor()
    cursor.execute('''
        SELECT sender, from_stop, to_stop, route, travel_minutes, timestamp
        FROM reports
        ORDER BY timestamp DESC
        LIMIT ?
    ''', (limit,))
    results = cursor.fetchall()
    conn.close()
    return results


def get_stats():
    conn = sqlite3.connect("busboard.db")
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM reports")
    total_reports = cursor.fetchone()[0]

    cursor.execute('''
        SELECT COUNT(*) FROM reports
        WHERE datetime(timestamp) >= datetime('now', '-1 hour')
    ''')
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
        SELECT COUNT(DISTINCT sender) FROM reports
    ''')
    unique_users = cursor.fetchone()[0]

    conn.close()
    return {
        "total_reports": total_reports,
        "last_hour": last_hour,
        "busiest_route": busiest[0] if busiest else "N/A",
        "unique_users": unique_users
    }

def get_all_routes():
    conn = sqlite3.connect("busboard.db")
    cursor = conn.cursor()
    cursor.execute('''
        SELECT stop_name, route, order_index
        FROM routes
        ORDER BY route, order_index
    ''')
    results = cursor.fetchall()
    conn.close()
    return results

def get_recent_user_report(sender):
    conn = sqlite3.connect("busboard.db")
    cursor = conn.cursor()
    cursor.execute('''
        SELECT timestamp FROM reports
        WHERE sender = ?
        AND datetime(timestamp) >= datetime('now', '-10 minutes')
        ORDER BY timestamp DESC
        LIMIT 1
    ''', (sender,))
    result = cursor.fetchone()
    conn.close()
    return result

def get_next_stop(stop_name, route):
    conn = sqlite3.connect("busboard.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT order_index FROM routes WHERE stop_name = ? AND route = ?",
        (stop_name, route)
    )
    result = cursor.fetchone()

    if not result:
        conn.close()
        return None, None

    current_order = result[0]

    cursor.execute(
        "SELECT stop_name, minutes_from_start FROM routes WHERE route = ? AND order_index = ?",
        (route, current_order + 1)
    )
    next_result = cursor.fetchone()

    if not next_result:
        conn.close()
        return None, None

    next_stop_name = next_result[0]
    next_mins = next_result[1]

    cursor.execute(
        "SELECT minutes_from_start FROM routes WHERE stop_name = ? AND route = ?",
        (stop_name, route)
    )
    current_mins = cursor.fetchone()[0]

    conn.close()
    return next_stop_name, next_mins - current_mins

def get_all_stop_names():
    conn = sqlite3.connect("busboard.db")
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT stop_name FROM routes")
    results = [row[0] for row in cursor.fetchall()]
    conn.close()
    return results