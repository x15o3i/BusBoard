# BusBoard — Full Project Specification & Codebase

**Version:** 1.0  
**Date:** July 2026  
**Status:** Complete Reference  

---

## 1. Project Overview & Pitch

BusBoard is a crowdsourced, SMS/WhatsApp-based bus arrival estimation system tailored for Lagos BRT (Bus Rapid Transit) commuters. 
Commuters waiting at bus stops face long, unpredictable wait times due to the absence of real-time passenger information systems (departure boards, official apps, or GPS hardware on buses).

BusBoard addresses this by turning passengers on buses into live sensors. 
* **Crowdsourced Boarding Reports:** When a passenger boards a BRT bus, they text a WhatsApp command: `boarded [your stop] [destination]`.
* **Estimated Arrival Time Queries:** A commuter waiting at a stop queries the bot with: `[your stop] [destination]`.
* **Accuracy Model:** The bot computes travel times using the **OpenRouteService API** for driving times, offset by the time elapsed since the report. Recent reports are cached in an SQLite database and expire after 15 minutes to guarantee freshness.

---

## 2. Technical Stack

* **Language:** Python 3.14+
* **Framework:** Flask (Web Server & Admin Dashboard)
* **API Integrations:** WhatsApp Cloud API (Meta Graph API v18.0) & OpenRouteService (ORS) API
* **Database:** SQLite (`busboard.db`)
* **Tunneling (Local Dev):** ngrok
* **Frontend:** HTML5, CSS3 (variables, grid/flexbox), Vanilla JavaScript (Intersection Observer, Fetch API, Accordions)

---

## 3. System Architecture & Request Flows

### 3.1 Architecture Overview

```
                        +----------------------+
                        |   Meta Cloud API     |
                        +----------+-----------+
                                   |
                       POST /webhook (payload)
                                   v
+----------------------------------+----------------------------------+
| BusBoard Flask Backend (app.py)                                     |
|                                                                      |
|  +--------------------+   Process Message   +---------------------+  |
|  | Webhook Endpoint   +-------------------->+ Bot Handler         |  |
|  | (/webhook)         |                     | (bot.py)            |  |
|  +---------+----------+                     +----+-------+--------+  |
|            |                                     |       |           |
|     Render |                               Query |       | Calls     |
|            v                                     v       v           |
|  +---------+----------+                     +----+--+ +--+--------+  |
|  | Admin Dashboards   |                     | SQLite| | ORS API   |  |
|  | (/dashboard, etc.) |                     | DB    | | (Directions|  |
|  +--------------------+                     +-------+ +-----------+  |
+---------------------------------------------------------------------+
```

### 3.2 Request Flows

#### 1. Webhook Handshake (GET /webhook)
During setup, Meta sends a GET request to `/webhook` containing `hub.mode`, `hub.verify_token`, and `hub.challenge`. The server verifies that `hub.verify_token` matches the configured token and returns `hub.challenge` as plain text with a `200` status.

#### 2. Boarding Report Flow (POST /webhook)
* Commuter sends `boarded Ojota CMS` to WhatsApp.
* Meta forwards the message payload to the Flask `/webhook` POST route.
* `app.py` passes the payload to `bot.py` via `parse_message()`.
* `bot.py:process_message()` triggers `handle_board()`.
* `handle_board()` checks route availability using `resolve_route()`.
* If a route is resolved, it requests real-time travel duration from OpenRouteService (`get_realtime_travel()`).
* The report is logged to SQLite (`reports` table).
* The bot sends a reply containing the ETA for the next stop and the total travel time.

#### 3. Wait Time Query Flow (POST /webhook)
* Commuter sends `Ojota CMS` to WhatsApp.
* `bot.py:process_message()` routing defaults to `handle_query()`.
* `handle_query()` retrieves recent reports (<= 15 minutes old) for that route from SQLite.
* For each report, the bus's current position is extrapolated:  
  $$\text{Bus Position} = \text{Reported Stop Minutes} + \text{Minutes Elapsed Since Report}$$
* The estimated wait time for the querying user is computed as:  
  $$\text{Minutes to You} = \text{Your Stop Minutes} - \text{Bus Position}$$
* Candidates with $\text{Minutes to You} \ge 0$ are sorted. The closest and second-closest ETAs are returned to the user.

---

## 4. Detailed Database Schema

The SQLite database (`busboard.db`) is initialized and seeded on startup by `app.py` through calls to `init_db()` and `seed_routes()`. It contains three tables:

### 4.1 Table: `routes`
Stores static stop information along defined BRT lines, mapping each stop's order and nominal driving distance from the origin.

```sql
CREATE TABLE routes (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    stop_name           TEXT NOT NULL,
    route               TEXT NOT NULL,
    order_index         INTEGER NOT NULL,
    minutes_from_start  INTEGER NOT NULL
);
```

### 4.2 Table: `reports`
Logs live crowdsourced bus boarding reports. Used for calculating dynamic ETAs.

```sql
CREATE TABLE reports (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    sender          TEXT NOT NULL,
    from_stop       TEXT NOT NULL,
    to_stop         TEXT NOT NULL,
    route           TEXT NOT NULL,
    travel_minutes  INTEGER,
    timestamp       DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

### 4.3 Table: `waitlist`
Captures user signup information from the landing page waitlist form.

```sql
CREATE TABLE waitlist (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT,
    contact     TEXT NOT NULL,
    email       TEXT,
    source      TEXT,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

---

## 5. Core Algorithmic Details

### 5.1 Route Resolution Logic (`resolve_route`)
When a user provides a starting stop and destination, the system resolves the matching route:
1. It looks up all unique routes in the database.
2. For each route, it checks if both `from_stop` and `to_stop` exist.
3. It confirms that the direction is correct by validating that `from_stop.order_index < to_stop.order_index`.
4. It returns the resolved route identifier (e.g., `IKORODU` or `IKEJA-FROM-IKORODU`).

### 5.2 Stop Fuzzy Matching (`suggest_stop`)
To handle spelling variations in SMS/WhatsApp messages, fuzzy matching works as follows:
1. Performs substring checks (`input_lower in stop_lower` or vice-versa) and scores these matches highest (score `0`).
2. Calculates a character containment ratio:
   $$\text{Ratio} = \frac{\text{matching characters}}{\max(\text{len(input)}, \text{len(stop)})}$$
3. Filters stops with a ratio $\ge 0.6$ and sorts them by distance from a perfect match. Returns the top 3 suggestions.

### 5.3 Waiting Time Calculation
When a stop is queried, the wait time is calculated dynamically:
$$\text{Minutes to You} = \text{My Stop Minutes} - (\text{Reported Stop Minutes} + \text{Minutes Since Report})$$
* **Example:**
  * Route: Ikeja to Ikorodu. Stop offsets: Ikeja (0m), Ketu (15m), Ojota (20m), Mile 12 (30m).
  * User A boarded at **Ketu** (15m) and reported it **5 minutes ago**.
  * User B queries wait time at **Mile 12** (30m).
  * Calculation:  
    $$\text{Bus Position} = 15\text{m} + 5\text{m} = 20\text{m}$$
    $$\text{Wait Time} = 30\text{m} - 20\text{m} = 10\text{m}$$
  * Result: The bot replies that a bus is 10 minutes away from Mile 12.

---

## 6. Complete Codebase Files

This section lists the exact file structures and full code contents.

### 6.1 Directory Tree Structure
```text
BusBoard/
├── .gitignore
├── Procfile
├── requirements.txt
├── config.py
├── app.py
├── bot.py
├── database.py
├── setup_routes.py
├── index.html
├── main.js
├── style.css
└── dashboard.css
```

---

### 6.2 [MODIFY] [config.py](file:///c:/Users/Fulfilled/dev/BusBoard/config.py)
```python
"""Configuration settings for BusBoard WhatsApp bot."""

# WhatsApp API credentials
ACCESS_TOKEN = "EAAOQebSat24BRsutn1FluGtGjlsZAlCwOVY74x4d3tiNGfdRCRjAj2e6m47xBsfiBu4qoQP7LXiBj0CE965VkFKtFlvt3yPYw20yEWhUtKyoyFqt0WbGI7jNFvVSiSrmYLZCSN9Yl4KdbcJ39hZAh1vZAGpA7oeeKHMOwrWMf6g1qqwyWVlr4PvkoklBy5IcEgZDZD"  # noqa: E501
PHONE_NUMBER_ID = "1160009320527557"
VERIFY_TOKEN = "busboard_verify_token"
ORS_API_KEY = "eyJvcmciOiI1YjNjZTM1OTc4NTExMTAwMDFjZjYyNDgiLCJpZCI6Ijg1NDZjOTA2YzI2MjRmOTM4ZTQ2MjIwZTUzMDFiZDk1IiwiaCI6Im11cm11cjY0In0="

# Admin Dashboard Auth
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "busboard_admin_secret_123"
```

---

### 6.3 [MODIFY] [database.py](file:///c:/Users/Fulfilled/dev/BusBoard/database.py)
```python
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
```

---

### 6.4 [MODIFY] [bot.py](file:///c:/Users/Fulfilled/dev/BusBoard/bot.py)
```python
"""Bot functionality for sending and parsing WhatsApp messages."""

import requests
import sqlite3
import config
from database import log_report, get_recent_reports, get_stop_minutes, get_stop_order, get_next_stop
from datetime import datetime

STOP_COORDINATES = {
    "Ikeja":            (3.3360, 6.5956),
    "Ketu":             (3.3900, 6.5700),
    "Ojota":            (3.3800, 6.5600),
    "Mile 12":          (3.3900, 6.6000),
    "Ikorodu":          (3.5200, 6.6100),
    "Oshodi":           (3.3300, 6.5550),
    "Mushin":           (3.3500, 6.5300),
    "Yaba":             (3.3700, 6.5050),
    "Ojuelegba":        (3.3583, 6.5022),
    "National Theatre": (3.3750, 6.4969),
    "CMS":              (3.3903, 6.4541),
    "Agege":            (3.3100, 6.6200),
    "Ayobo":            (3.2700, 6.6400),
    "Abule Egba":       (3.2700, 6.6300),
}


def send_message(to, message):
    url = f"https://graph.facebook.com/v18.0/{config.PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {config.ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": message}
    }
    response = requests.post(url, headers=headers, json=payload)
    return response.json()


def parse_message(data):
    try:
        message = data["entry"][0]["changes"][0]["value"]["messages"][0]
        sender = message["from"]
        text = message["text"]["body"].strip().lower()
        return sender, text
    except (KeyError, IndexError):
        return None, None


def get_realtime_travel(from_stop, to_stop):
    from_coords = STOP_COORDINATES.get(from_stop)
    to_coords = STOP_COORDINATES.get(to_stop)

    if not from_coords or not to_coords:
        return None

    url = "https://api.openrouteservice.org/v2/directions/driving-car"
    headers = {
        "Authorization": config.ORS_API_KEY,
        "Content-Type": "application/json"
    }
    payload = {
        "coordinates": [
            [from_coords[0], from_coords[1]],
            [to_coords[0], to_coords[1]]
        ]
    }

    try:
        response = requests.post(url, headers=headers, json=payload)
        data = response.json()
        seconds = data["routes"][0]["summary"]["duration"]
        return round(seconds / 60)
    except Exception:
        return None


def resolve_route(from_stop, to_stop):
    conn = sqlite3.connect("busboard.db")
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT route FROM routes")
    all_routes = [r[0] for r in cursor.fetchall()]
    conn.close()

    for route in all_routes:
        f_mins = get_stop_minutes(from_stop, route)
        t_mins = get_stop_minutes(to_stop, route)
        if f_mins is not None and t_mins is not None and f_mins < t_mins:
            return route

    return None


def suggest_stop(input_stop):
    from database import get_all_stop_names
    stops = get_all_stop_names()
    input_lower = input_stop.lower().strip()

    scored = []
    for stop in stops:
        stop_lower = stop.lower()

        if input_lower in stop_lower or stop_lower in input_lower:
            scored.append((0, stop))
            continue

        match_count = sum(1 for c in input_lower if c in stop_lower)
        ratio = match_count / max(len(input_lower), len(stop_lower))

        if ratio >= 0.6:
            scored.append((1 - ratio, stop))

    scored.sort(key=lambda x: x[0])
    return [s[1] for s in scored[:3]]


def handle_board(sender, parts):
    if len(parts) < 3:
        return "To report boarding send: boarded [your stop] [destination]\nExample: boarded ikeja ikorodu"

    from_stop = parts[1].title()
    to_stop = " ".join(parts[2:]).title()

    route = resolve_route(from_stop, to_stop)
    if route is None:
        suggestions = suggest_stop(from_stop)
        if suggestions:
            options = ", ".join(suggestions)
            return f"We don't recognise '{from_stop}' going to '{to_stop}'. Did you mean: {options}?"
        return f"We don't recognise that route. Text 'routes' to see all available stops."

    travel_minutes = get_realtime_travel(from_stop, to_stop)
    log_report(sender, from_stop, to_stop, route, travel_minutes)

    next_stop, minutes_to_next = get_next_stop(from_stop, route)

    message = f"Got it. Recorded a bus at {from_stop} heading to {to_stop}."

    if next_stop and minutes_to_next is not None:
        realtime_next = get_realtime_travel(from_stop, next_stop)
        eta = realtime_next if realtime_next else minutes_to_next
        message += f"\n\n🚏 Next stop: {next_stop} (~{eta} min away)"

    if travel_minutes:
        message += f"\n🏁 Total travel time to {to_stop}: ~{travel_minutes} mins"

    message += "\n\nThanks for reporting!"
    return message


def handle_query(sender, parts):
    if len(parts) < 2:
        return "To check a bus send: [your stop] [destination]\nExample: national theatre ikorodu"

    to_stop = parts[-1].title()
    from_stop = " ".join(parts[:-1]).title()

    route = resolve_route(from_stop, to_stop)
    if route is None:
        suggestions = suggest_stop(from_stop)
        if suggestions:
            options = ", ".join(suggestions)
            return f"We don't recognise '{from_stop}'. Did you mean: {options}?"
        return f"We don't recognise '{from_stop}'. Text 'routes' to see all available stops."

    my_minutes = get_stop_minutes(from_stop, route)

    reports = get_recent_reports(route)
    if not reports:
        return f"No recent bus reports for this route. Be the first — board a bus and text: boarded {from_stop.lower()} {to_stop.lower()}"

    candidates = []

    for reported_stop, timestamp, travel_minutes, reported_minutes in reports:
        minutes_since_report = (datetime.utcnow() - datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S")).seconds // 60
        bus_position_minutes = reported_minutes + minutes_since_report
        minutes_to_you = my_minutes - bus_position_minutes

        if minutes_to_you >= 0:
            candidates.append((minutes_to_you, reported_stop))

    if not candidates:
        return f"All recent buses have already passed {from_stop}. Waiting for new reports."

    candidates.sort(key=lambda x: x[0])
    closest_minutes, closest_stop = candidates[0]

    if len(candidates) > 1:
        second_minutes = candidates[1][0]
        if closest_minutes == 0:
            return (f"🚌 A bus is arriving at {from_stop} now (boarded at {closest_stop}).\n"
                    f"Another bus is {second_minutes} minute(s) behind.")
        return (f"🚌 Next bus to {to_stop}: ~{closest_minutes} minute(s) away from {from_stop} (boarded at {closest_stop}).\n"
                f"Another bus is {second_minutes} minute(s) away.")
    else:
        if closest_minutes == 0:
            return f"🚌 A bus is arriving at {from_stop} now."
        return f"🚌 Next bus to {to_stop}: ~{closest_minutes} minute(s) away from {from_stop}."


def handle_routes():
    from database import get_all_routes
    routes = get_all_routes()

    if not routes:
        return "No routes available yet."

    message = "🚌 Available BusBoard Routes\n"
    message += "─────────────────────\n"

    current_route = None
    for stop_name, route, order_index in routes:
        if route != current_route:
            current_route = route
            message += f"\n📍 {route}\n"
        arrow = "└─" if order_index == 0 else "  →"
        message += f"{arrow} {stop_name}\n"

    message += "\n─────────────────────"
    message += "\nTo board: boarded [your stop] [destination]"
    message += "\nExample: boarded ikeja ikorodu"
    return message


def process_message(sender, text):
    parts = text.strip().lower().split()

    if not parts:
        return get_help()

    if parts[0] == "boarded":
        return handle_board(sender, parts)
    elif parts[0] == "routes":
        return handle_routes()
    elif parts[0] == "help":
        return get_help()
    else:
        return handle_query(sender, parts)


def get_help():
    return (
        "Welcome to BusBoard 🚌\n\n"
        "Commands:\n"
        "1. Report a bus:\n"
        "   boarded [your stop] [destination]\n"
        "   Example: boarded ikeja ikorodu\n"
        "   Example: boarded ikorodu ikeja\n\n"
        "2. Check next bus:\n"
        "   [your stop] [destination]\n"
        "   Example: ojota ikorodu\n"
        "   Example: ketu ikeja\n\n"
        "3. routes - see all routes and stops\n\n"
        "4. help - show this message"
    )
```

---

### 6.5 [MODIFY] [app.py](file:///c:/Users/Fulfilled/dev/BusBoard/app.py)
```python
"""Flask webhook server for WhatsApp BusBoard bot."""

from flask import Flask, request, jsonify, send_from_directory, Response
import os
import csv
import io
import config
from functools import wraps
from bot import parse_message, process_message, send_message
from database import (
    init_db, seed_routes,
    add_waitlist_entry, get_waitlist_entries,
    get_all_reports, get_stats
)

def check_auth(username, password):
    """This function is called to check if a username / password combination is valid."""
    return username == config.ADMIN_USERNAME and password == config.ADMIN_PASSWORD

def authenticate():
    """Sends a 401 response that enables basic auth"""
    return Response(
    'Could not verify your access level for that URL.\n'
    'You have to login with proper credentials', 401,
    {'WWW-Authenticate': 'Basic realm="BusBoard Admin"'})

def requires_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.authorization
        if not auth or not check_auth(auth.username, auth.password):
            return authenticate()
        return f(*args, **kwargs)
    return decorated

app = Flask(__name__)
init_db()
seed_routes()


@app.route("/")
def landing_page():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    return send_from_directory(base_dir, "index.html")


@app.route("/style.css")
def stylesheet():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    return send_from_directory(base_dir, "style.css")


@app.route("/main.js")
def javascript():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    return send_from_directory(base_dir, "main.js")


@app.route("/dashboard.css")
def dashboard_css():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    return send_from_directory(base_dir, "dashboard.css")


@app.route("/webhook", methods=["GET"])
def verify_webhook():
    """Verify webhook token for Facebook Messenger."""
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if mode == "subscribe" and token == config.VERIFY_TOKEN:
        print("Webhook verified")
        return challenge, 200
    return "Forbidden", 403


@app.route("/webhook", methods=["POST"])
def receive_message():
    """Receive and process incoming messages from WhatsApp."""
    data = request.get_json()
    sender, text = parse_message(data)

    if sender and text:
        reply = process_message(sender, text)
        send_message(sender, reply)

    return jsonify({"status": "ok"}), 200


@app.route("/waitlist", methods=["POST"])
def waitlist():
    if request.is_json:
        payload = request.get_json(silent=True) or {}
        name = (payload.get("name") or "").strip()
        contact = (payload.get("contact") or "").strip()
        email = (payload.get("email") or "").strip()
        source = (payload.get("source") or "landing").strip()
    else:
        name = (request.form.get("name") or "").strip()
        contact = (request.form.get("contact") or "").strip()
        email = (request.form.get("email") or "").strip()
        source = (request.form.get("source") or "landing").strip()

    if not contact:
        return jsonify({"ok": False, "error": "Contact is required"}), 400

    saved = add_waitlist_entry(name, contact, email, source)
    if not saved:
        return jsonify({"ok": False, "error": "Unable to save"}), 400

    return jsonify({"ok": True}), 200


@app.route("/dashboard")
@requires_auth
def dashboard():
    reports = get_all_reports()
    stats = get_stats()

    rows = ""
    for r in reports:
        sender, from_stop, to_stop, route, travel_minutes, timestamp = r
        masked = sender[:4] + "****" + sender[-2:]
        travel = f"{travel_minutes} mins" if travel_minutes else "—"
        rows += f"""
        <tr>
            <td>{masked}</td>
            <td>{from_stop}</td>
            <td>{to_stop}</td>
            <td><span class="tag">{route}</span></td>
            <td>{travel}</td>
            <td class="muted">{timestamp}</td>
        </tr>
        """

    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>BusBoard — Admin Dashboard</title>
        <link rel="stylesheet" href="/dashboard.css">
        <link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><rect width=%22100%22 height=%22100%22 rx=%2225%22 fill=%22%23011b44%22/><text x=%2252%25%22 y=%2252%25%22 dominant-baseline=%22middle%22 text-anchor=%22middle%22 font-family=%22sans-serif%22 font-size=%2250%22 font-weight=%22bold%22 fill=%22%23ffffff%22>BB</text></svg>" type="image/svg+xml">
    </head>
    <body>
        <header>
            <a class="logo" href="/">
                <span class="badge">BB</span>
                BusBoard
            </a>
            <div class="header-nav">
                <a class="btn" href="/waitlist-dashboard">Waitlist</a>
                <a class="btn" href="/dashboard">↻ Refresh</a>
                <span class="live-badge"><span class="dot"></span> Live</span>
            </div>
        </header>

        <main>
            <div class="page-title">Admin Dashboard</div>
            <div class="page-sub">Real-time bus activity across all routes · auto-refreshes every 30 s</div>

            <div class="stats-grid">
                <div class="stat-card">
                    <div class="stat-label">Total Reports</div>
                    <div class="stat-value">{stats['total_reports']}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Last Hour</div>
                    <div class="stat-value accent">{stats['last_hour']}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Unique Users</div>
                    <div class="stat-value">{stats['unique_users']}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Busiest Route</div>
                    <div class="stat-value" style="font-size:20px;letter-spacing:-0.5px">{stats['busiest_route']}</div>
                </div>
            </div>

            <div class="card">
                <div class="card-header">
                    <span class="card-title">Recent Reports</span>
                </div>
                <table>
                    <thead>
                        <tr>
                            <th>User</th>
                            <th>Boarded At</th>
                            <th>Heading To</th>
                            <th>Route</th>
                            <th>Travel Time</th>
                            <th>Timestamp</th>
                        </tr>
                    </thead>
                    <tbody>
                        {'<tr><td colspan="6" class="empty">No reports yet</td></tr>' if not reports else rows}
                    </tbody>
                </table>
            </div>
        </main>

        <script>setTimeout(() => location.reload(), 30000);</script>
    </body>
    </html>
    """
    return html




@app.route("/waitlist-dashboard")
@requires_auth
def waitlist_dashboard():
    entries = get_waitlist_entries()

    rows = ""
    for name, contact, email, source, created_at in entries:
        name_text = name if name else "-"
        email_text = email if email else "-"
        rows += f"""
        <tr>
            <td>{name_text}</td>
            <td>{contact}</td>
            <td>{email_text}</td>
            <td>{source}</td>
            <td class=\"muted\">{created_at}</td>
        </tr>
        """

    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>BusBoard — Waitlist</title>
        <link rel="stylesheet" href="/dashboard.css">
        <link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><rect width=%22100%22 height=%22100%22 rx=%2225%22 fill=%22%23011b44%22/><text x=%2252%25%22 y=%2252%25%22 dominant-baseline=%22middle%22 text-anchor=%22middle%22 font-family=%22sans-serif%22 font-size=%2250%22 font-weight=%22bold%22 fill=%22%23ffffff%22>BB</text></svg>" type="image/svg+xml">
    </head>
    <body>
        <header>
            <a class="logo" href="/">
                <span class="badge">BB</span>
                BusBoard
            </a>
            <div class="header-nav">
                <a class="btn" href="/dashboard">Reports</a>
                <a class="btn" href="/waitlist-export">⬇ Export CSV</a>
                <a class="btn" href="/waitlist-dashboard">↻ Refresh</a>
            </div>
        </header>

        <main>
            <div class="page-title">Waitlist Dashboard</div>
            <div class="page-sub">Most recent signups from the landing page</div>

            <div class="card">
                <div class="card-header">
                    <span class="card-title">Waitlist Signups ({len(entries)})</span>
                </div>
                <table>
                    <thead>
                        <tr>
                            <th>Name</th>
                            <th>Contact</th>
                            <th>Email</th>
                            <th>Source</th>
                            <th>Signed Up</th>
                        </tr>
                    </thead>
                    <tbody>
                        {'<tr><td colspan="5" class="empty">No waitlist signups yet</td></tr>' if not entries else rows}
                    </tbody>
                </table>
            </div>
        </main>
    </body>
    </html>
    """
    return html


@app.route("/waitlist-export")
@requires_auth
def waitlist_export():
    entries = get_waitlist_entries()
    
    si = io.StringIO()
    cw = csv.writer(si)
    # Write header
    cw.writerow(["Name", "Contact", "Email", "Source", "Signed Up"])
    
    # Write data
    for entry in entries:
        cw.writerow(entry)
        
    output = si.getvalue()
    si.close()
    
    return Response(
        output,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=busboard_waitlist.csv"}
    )


if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
```

---

### 6.6 [MODIFY] [setup_routes.py](file:///c:/Users/Fulfilled/dev/BusBoard/setup_routes.py)
```python
"""Fetch real travel times between stops using OpenRouteService."""

import time
import requests
import sqlite3
import config

ROUTES = {
    "IKORODU": [
        ("Ikeja",           3.3360, 6.5956),
        ("Ketu",            3.3900, 6.5700),
        ("Ojota",           3.3800, 6.5600),
        ("Mile 12",         3.3900, 6.6000),
        ("Ikorodu",         3.5200, 6.6100),
    ],
    "CMS": [
        ("Ikeja",           3.3360, 6.5956),
        ("Oshodi",          3.3300, 6.5550),
        ("Mushin",          3.3500, 6.5300),
        ("Yaba",            3.3700, 6.5050),
        ("Ojuelegba",       3.3583, 6.5022),
        ("National Theatre",3.3750, 6.4969),
        ("CMS",             3.3903, 6.4541),
    ],
    "AYOBO": [
        ("Ikeja",           3.3360, 6.5956),
        ("Agege",           3.3100, 6.6200),
        ("Ayobo",           3.2700, 6.6400),
    ],
    "ABULE EGBA": [
        ("Ikeja",           3.3360, 6.5956),
        ("Agege",           3.3100, 6.6200),
        ("Abule Egba",      3.2700, 6.6300),
    ],
    "IKEJA-FROM-IKORODU": [
        ("Ikorodu",         3.5200, 6.6100),
        ("Mile 12",         3.3900, 6.6000),
        ("Ojota",           3.3800, 6.5600),
        ("Ketu",            3.3900, 6.5700),
        ("Ikeja",           3.3360, 6.5956),
    ],
    "IKEJA-FROM-CMS": [
        ("CMS",             3.3903, 6.4541),
        ("National Theatre", 3.3750, 6.4969),
        ("Ojuelegba",       3.3583, 6.5022),
        ("Yaba",            3.3700, 6.5050),
        ("Mushin",          3.3500, 6.5300),
        ("Oshodi",          3.3300, 6.5550),
        ("Ikeja",           3.3360, 6.5956),
    ],
    "IKEJA-FROM-AYOBO": [
        ("Ayobo",           3.2700, 6.6400),
        ("Agege",           3.3100, 6.6200),
        ("Ikeja",           3.3360, 6.5956),
    ],
    "IKEJA-FROM-ABULE EGBA": [
        ("Abule Egba",      3.2700, 6.6300),
        ("Agege",           3.3100, 6.6200),
        ("Ikeja",           3.3360, 6.5956),
    ],
}


def get_travel_time(from_coords: tuple, to_coords: tuple) -> int:
    """Fetch travel time between two coordinates using OpenRouteService.

    Args:
        from_coords: Tuple of (longitude, latitude) for origin.
        to_coords: Tuple of (longitude, latitude) for destination.

    Returns:
        Travel time in minutes, or None if request fails.
    """
    # Sleep to avoid rate limits (OpenRouteService has a 40 req/min limit for free tier)
    time.sleep(1.5)
    
    url = "https://api.openrouteservice.org/v2/directions/driving-car"
    headers = {
        "Authorization": config.ORS_API_KEY,
        "Content-Type": "application/json",
    }
    payload = {
        "coordinates": [
            [from_coords[0], from_coords[1]],
            [to_coords[0], to_coords[1]],
        ]
    }
    try:
        response = requests.post(url, headers=headers, json=payload)
        if response.status_code != 200:
            print(f"  API Error: Status {response.status_code} - {response.text}")
            return None
        
        data = response.json()
        if not isinstance(data, dict) or "routes" not in data:
            print(f"  Unexpected API Response format: {data}")
            return None
            
        seconds = data["routes"][0]["summary"]["duration"]
        return round(seconds / 60)
    except Exception as e:
        print(f"  Error: {e}")
        return None


def update_routes() -> None:
    """Fetch real travel times for all routes and update the database."""
    new_route_data = []  # List of tuples: (stop_name, route_name, index, minutes)
    routes_to_delete = set()

    for route_name, stops in ROUTES.items():
        print(f"\nProcessing route: {route_name}")
        origin_coords = (stops[0][1], stops[0][2])
        routes_to_delete.add(route_name)

        for index, (stop_name, lon, lat) in enumerate(stops):
            if index == 0:
                minutes = 0
            else:
                minutes = get_travel_time(origin_coords, (lon, lat))
                if minutes is None:
                    print(f"  Skipping {stop_name}")
                    continue

            new_route_data.append((stop_name, route_name, index, minutes))
            print(f"  {stop_name}: {minutes} mins from {stops[0][0]}")

    # Write to database in a single fast transaction
    print("\nSaving updated routes to database...")
    try:
        conn = sqlite3.connect("busboard.db")
        cursor = conn.cursor()
        
        for route_name in routes_to_delete:
            cursor.execute("DELETE FROM routes WHERE route = ?", (route_name,))
            
        cursor.executemany(
            "INSERT INTO routes (stop_name, route, order_index, minutes_from_start) VALUES (?, ?, ?, ?)",
            new_route_data
        )
        conn.commit()
        print("Database updated successfully.")
    except Exception as e:
        print(f"Error updating database: {e}")
    finally:
        if 'conn' in locals():
            conn.close()

    print("\nAll routes updated.")


if __name__ == "__main__":
    update_routes()
```

---

### 6.7 [MODIFY] [requirements.txt](file:///c:/Users/Fulfilled/dev/BusBoard/requirements.txt)
```text
flask
requests
gunicorn
```

---

### 6.8 [MODIFY] [Procfile](file:///c:/Users/Fulfilled/dev/BusBoard/Procfile)
```text
web: gunicorn app:app
```

---

### 6.9 [MODIFY] [.gitignore](file:///c:/Users/Fulfilled/dev/BusBoard/.gitignore)
```text
# Node.js
node_modules/

# Python
__pycache__/
*.py[cod]
*$py.class
venv/
.venv/
ENV/
env.bak/
venv.bak/

# Environment variables and secrets
config.py
.env

# Database
*.db
*.sqlite3

# Generated slides and lock files
*.pptx
~$*.pptx

# OS Files
.DS_Store
Thumbs.db
```

---

### 6.10 [MODIFY] [index.html](file:///c:/Users/Fulfilled/dev/BusBoard/index.html)
```html
<!doctype html>
<html lang="en">

<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>BusBoard - WhatsApp bus arrival times for Lagos BRT</title>
  <meta name="description"
    content="BusBoard turns WhatsApp messages into real-time Lagos BRT arrival estimates. No app, no accounts, just text." />
  <link
    href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap"
    rel="stylesheet" />
  <link rel="stylesheet" href="style.css?v=3" />
  <link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><rect width=%22100%22 height=%22100%22 rx=%2225%22 fill=%22%23011b44%22/><text x=%2252%25%22 y=%2252%25%22 dominant-baseline=%22middle%22 text-anchor=%22middle%22 font-family=%22sans-serif%22 font-size=%2250%22 font-weight=%22bold%22 fill=%22%23ffffff%22>BB</text></svg>" type="image/svg+xml">
</head>

<body>
  <div class="page">
    <div class="container">
      <header>
        <div class="brand">
          <span class="brand-badge">BB</span>
          BusBoard
        </div>
        <nav>
          <a href="#how">How it works</a>
          <a href="#why">Why it matters</a>
          <a href="#routes">Routes</a>
          <a href="#faq">FAQ</a>
        </nav>
        <a class="cta-secondary" href="#start">Join waitlist</a>
      </header>

      <section class="hero">
        <div class="hero-copy reveal" data-delay="0s">
          <h1 class="hero-title">Know when the next BRT arrives <span>on WhatsApp</span>.</h1>
          <p class="hero-sub">BusBoard turns rider messages into live arrival estimates. No app. No accounts. Just text
            when you board, and everyone else gets the ETA.</p>
          <div class="hero-actions">
            <a class="cta-button" href="#start">Get early access</a>
            <a class="cta-secondary" href="#how">See the flow</a>
          </div>
          <div class="meta-strip">
            <span>Works on any phone</span>
            <span>Powered by riders</span>
            <span>15-minute live data window</span>
          </div>
        </div>

        <div class="hero-visual reveal" data-delay="0.1s">
          <div class="board">
            <div class="board-top">
              <span>Lagos BRT - Live feed</span>
              <span class="live-dot" aria-hidden="true"></span>
            </div>
            <div class="board-row">
              <strong>Ojota - CMS</strong>
              <div class="slot-wrapper"><div class="slot-reel"><span>6 min</span><span>5 min</span><span>6 min</span></div></div>
              <div class="slot-wrapper"><div class="slot-reel delay-2"><span>Boarded at Ketu</span><span>Passing Ojota</span><span>Boarded at Ketu</span></div></div>
            </div>
            <div class="board-row">
              <strong>Mile 12 - Ikorodu</strong>
              <div class="slot-wrapper"><div class="slot-reel delay-1"><span>11 min</span><span>10 min</span><span>11 min</span></div></div>
              <div class="slot-wrapper"><div class="slot-reel delay-3"><span>Boarded at Ojota</span><span>Approaching Mile 12</span><span>Boarded at Ojota</span></div></div>
            </div>
            <div class="board-row">
              <strong>Yaba - Ikeja</strong>
              <div class="slot-wrapper"><div class="slot-reel delay-2"><span>4 min</span><span>3 min</span><span>4 min</span></div></div>
              <div class="slot-wrapper"><div class="slot-reel delay-1"><span>Boarded at Mushin</span><span>Arriving Yaba</span><span>Boarded at Mushin</span></div></div>
            </div>
          </div>

          <div class="chat-stack">
            <div class="chat-bubble">Passenger: <strong>boarded</strong> ikeja ikorodu</div>
            <div class="chat-bubble">BusBoard: Next bus to Ikorodu is 12 minutes away from Ojota.</div>
          </div>

          <div class="community-card">
            <div class="avatar-stack">
              <div class="avatar" style="background: #e6f2ff; color: #0e60e2;">OO</div>
              <div class="avatar" style="background: #fdf3c7; color: #d97706;">KA</div>
              <div class="avatar" style="background: #dcfce7; color: #166534;">JD</div>
            </div>
            <div class="community-text">
              <strong>+1.2k riders</strong><br>active today
            </div>
          </div>
        </div>
      </section>

      <section class="section" id="how">
        <div class="reveal" data-delay="0s">
          <h2 class="section-title">How BusBoard works</h2>
          <p class="section-sub">Every rider becomes a signal. The system stays light, fast, and accurate by relying on
            real people already on the bus.</p>
        </div>
        <div class="steps">
          <div class="step-card reveal" data-delay="0.05s">
            <div class="step-icon">
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <path d="M4 7h16v10H4z" stroke="#0f1c1f" stroke-width="1.6" />
                <path d="M7 7v-2h10v2" stroke="#0f1c1f" stroke-width="1.6" />
                <circle cx="8" cy="18" r="1.4" fill="#e85d04" />
                <circle cx="16" cy="18" r="1.4" fill="#e85d04" />
              </svg>
            </div>
            <div class="step-title">Riders report boarding</div>
            <div class="step-text">Send: "boarded ikeja ikorodu" when you hop on. It is a single message.</div>
          </div>
          <div class="step-card reveal" data-delay="0.1s">
            <div class="step-icon">
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <path d="M6 4h12v14H8l-2 2V4z" stroke="#0f1c1f" stroke-width="1.6" />
                <path d="M9 9h6" stroke="#0f1c1f" stroke-width="1.6" />
                <path d="M9 12h6" stroke="#0f1c1f" stroke-width="1.6" />
              </svg>
            </div>
            <div class="step-title">Passengers ask for ETAs</div>
            <div class="step-text">Waiting riders text their stop and destination to see the closest buses.</div>
          </div>
          <div class="step-card reveal" data-delay="0.15s">
            <div class="step-icon">
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <path d="M4 12h16" stroke="#0f1c1f" stroke-width="1.6" />
                <path d="M12 4v16" stroke="#0f1c1f" stroke-width="1.6" />
                <circle cx="12" cy="12" r="4" fill="#0f766e" />
              </svg>
            </div>
            <div class="step-title">Live arrival estimates</div>
            <div class="step-text">Reports stay fresh for 15 minutes, so every response reflects what is happening now.
            </div>
          </div>
        </div>
      </section>

      <section class="section" id="why">
        <div class="split">
          <div class="split-text reveal" data-delay="0s">
            <h2 class="section-title">Built for a city that moves fast and waits longer</h2>
            <p class="section-sub">Lagos BRT riders have no departure boards and no real-time data. BusBoard fixes that
              by turning the crowd into the sensor network.</p>
            <div class="stats-grid">
              <div class="stat">
                <div class="stat-value">0</div>
                <div class="stat-label">Apps to install</div>
              </div>
              <div class="stat">
                <div class="stat-value">1</div>
                <div class="stat-label">Message to report a bus</div>
              </div>
              <div class="stat">
                <div class="stat-value">15</div>
                <div class="stat-label">Minute freshness window</div>
              </div>
              <div class="stat">
                <div class="stat-value">100%</div>
                <div class="stat-label">WhatsApp based</div>
              </div>
            </div>
          </div>
          <div class="split-cards reveal" data-delay="0.1s">
            <div class="signal-card">
              <span>Rider powered routing</span>
              <strong>Real time signals</strong>
            </div>
            <div class="signal-card">
              <span>OpenRouteService</span>
              <strong>Reliable estimates</strong>
            </div>
          </div>
        </div>
      </section>

      <section class="section" id="routes">
        <div class="reveal" data-delay="0s">
          <h2 class="section-title">Covered routes today</h2>
          <p class="section-sub">BusBoard launches with the busiest Lagos BRT corridors, with two-way routing baked in.
          </p>
        </div>
        <div class="steps">
          <div class="step-card reveal" data-delay="0.05s">
            <div class="step-title">Ikeja to Ikorodu</div>
            <div class="step-text">Ikeja, Ketu, Ojota, Mile 12, Ikorodu</div>
          </div>
          <div class="step-card reveal" data-delay="0.1s">
            <div class="step-title">Ikeja to CMS</div>
            <div class="step-text">Ikeja, Oshodi, Mushin, Yaba, Ojuelegba, National Theatre, CMS</div>
          </div>
          <div class="step-card reveal" data-delay="0.15s">
            <div class="step-title">Ikeja to Ayobo and Abule Egba</div>
            <div class="step-text">Ikeja, Agege, Ayobo, Abule Egba</div>
          </div>
        </div>
      </section>

      <section class="section" id="start">
        <div class="cta-panel reveal" data-delay="0s">
          <div class="cta-copy">
            <h3>Ready to stop guessing?</h3>
            <p>Get BusBoard for your route and start sharing live arrival times. It is built for commuters first.</p>
            <div class="form-note">We only use this to send launch info.</div>
            <div class="form-status" id="waitlist-status" role="status" aria-live="polite"></div>
          </div>
          <form class="waitlist-form" id="waitlist-form" method="post" action="/waitlist" novalidate>
            <div class="form-field">
              <label for="waitlist-name">Name</label>
              <input id="waitlist-name" name="name" type="text" placeholder="Your name" autocomplete="name" />
            </div>
            <div class="form-field">
              <label for="waitlist-contact">WhatsApp number</label>
              <input id="waitlist-contact" name="contact" type="tel" placeholder="+234 812 000 0000" autocomplete="tel"
                required />
            </div>
            <div class="form-field">
              <label for="waitlist-email">Email</label>
              <input id="waitlist-email" name="email" type="email" placeholder="you@example.com" autocomplete="email" />
            </div>
            <input type="hidden" name="source" value="landing" />
            <button class="cta-button" type="submit">Join waitlist</button>
          </form>
        </div>
      </section>

      <section class="section" id="faq">
        <div class="reveal" data-delay="0s">
          <h2 class="section-title">FAQ</h2>
          <p class="section-sub">Everything commuters ask before they try it.</p>
        </div>
        <div class="faq">
          <div class="faq-item reveal" data-delay="0.05s">
            <button class="faq-trigger" aria-expanded="false">
              <span>Do I need an app?</span>
              <span class="faq-icon" aria-hidden="true">+</span>
            </button>
            <div class="faq-body">
              <p>No. BusBoard lives entirely inside WhatsApp. If you can text, you can use it.</p>
            </div>
          </div>
          <div class="faq-item reveal" data-delay="0.1s">
            <button class="faq-trigger" aria-expanded="false">
              <span>How accurate are the ETAs?</span>
              <span class="faq-icon" aria-hidden="true">+</span>
            </button>
            <div class="faq-body">
              <p>ETAs are based on the freshest rider reports and a routing estimate. Accuracy improves as more people
                report.</p>
            </div>
          </div>
          <div class="faq-item reveal" data-delay="0.15s">
            <button class="faq-trigger" aria-expanded="false">
              <span>Is my number shared with other users?</span>
              <span class="faq-icon" aria-hidden="true">+</span>
            </button>
            <div class="faq-body">
              <p>No. Your privacy is protected. Commuters only see wait estimates, never who reported them.</p>
            </div>
          </div>
        </div>
      </section>
    </div>

    <footer class="footer">
      <div class="container footer-top">
        <div class="footer-grid">
          <div class="footer-brand">
            <div class="footer-logo">
              <span class="badge">BB</span>
              BusBoard
            </div>
            <p>Crowdsourced BRT tracker for Lagos commuters. Know your wait, share your board, save time daily.</p>
          </div>
          <div>
            <div class="footer-col-title">Product</div>
            <div class="footer-links">
              <a class="footer-link" href="#how">How it works</a>
              <a class="footer-link" href="#why">Why it matters</a>
              <a class="footer-link" href="#routes">Routes</a>
            </div>
          </div>
          <div>
            <div class="footer-col-title">Admin</div>
            <div class="footer-links">
              <a class="footer-link" href="/dashboard">Reports</a>
              <a class="footer-link" href="/waitlist-dashboard">Waitlist</a>
            </div>
          </div>
          <div>
            <div class="footer-col-title">Legal</div>
            <div class="footer-links">
              <a class="footer-link" href="#">Privacy</a>
              <a class="footer-link" href="#">Terms</a>
            </div>
          </div>
        </div>
      </div>
      <div class="container footer-bottom">
        <div class="footer-copy">© 2026 BusBoard. Built in Lagos.</div>
        <div class="footer-tagline">Making Lagos transit predictable, one text at a time.</div>
      </div>
    </footer>
  </div>
  <script src="main.js"></script>
</body>

</html>
```

---

### 6.11 [MODIFY] [main.js](file:///c:/Users/Fulfilled/dev/BusBoard/main.js)
```javascript
if (window.location.hash) {
  history.replaceState(null, "", window.location.pathname + window.location.search);
}

// ── Smooth scroll for all internal anchor links ─────────────
document.querySelectorAll('a[href^="#"]').forEach((link) => {
  link.addEventListener("click", (e) => {
    const id = link.getAttribute("href").slice(1);
    const target = document.getElementById(id);
    if (target) {
      e.preventDefault();
      target.scrollIntoView({ behavior: "smooth", block: "start" });
      history.pushState(null, "", "#" + id);
    }
  });
});
document.documentElement.classList.add("js");
const revealItems = document.querySelectorAll(".reveal");
const observer = new IntersectionObserver((entries) => {
  entries.forEach((entry) => {
    if (entry.isIntersecting) {
      entry.target.classList.add("is-visible");
    }
  });
}, { threshold: 0.2 });

revealItems.forEach((item) => {
  const delay = item.getAttribute("data-delay");
  if (delay) {
    item.style.transitionDelay = delay;
  }
  observer.observe(item);
});

// ── FAQ accordion ──────────────────────────────────────────
document.querySelectorAll(".faq-trigger").forEach((trigger) => {
  trigger.addEventListener("click", () => {
    const item = trigger.closest(".faq-item");
    const isOpen = item.classList.contains("is-open");

    // Close all items
    document.querySelectorAll(".faq-item").forEach((el) => {
      el.classList.remove("is-open");
      el.querySelector(".faq-trigger").setAttribute("aria-expanded", "false");
    });

    // If it wasn't open, open it
    if (!isOpen) {
      item.classList.add("is-open");
      trigger.setAttribute("aria-expanded", "true");
    }
  });
});

const waitlistForm = document.getElementById("waitlist-form");
const waitlistStatus = document.getElementById("waitlist-status");
if (waitlistForm && waitlistStatus) {
  waitlistForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const submitButton = waitlistForm.querySelector("button[type='submit']");
    if (submitButton) {
      submitButton.disabled = true;
      submitButton.textContent = "Submitting...";
    }

    waitlistStatus.classList.remove("is-success", "is-error");
    waitlistStatus.textContent = "Submitting your request...";

    try {
      const response = await fetch(waitlistForm.action, {
        method: "POST",
        body: new FormData(waitlistForm),
        headers: { "Accept": "application/json" }
      });

      const data = await response.json().catch(() => ({}));
      if (response.ok && data.ok) {
        waitlistStatus.textContent = "Thanks! We will text you when BusBoard opens.";
        waitlistStatus.classList.add("is-success");
        waitlistForm.reset();
      } else {
        waitlistStatus.textContent = data.error || "Unable to submit. Please try again.";
        waitlistStatus.classList.add("is-error");
      }
    } catch (error) {
      waitlistStatus.textContent = "Network error. Please try again in a moment.";
      waitlistStatus.classList.add("is-error");
    } finally {
      if (submitButton) {
        submitButton.disabled = false;
        submitButton.textContent = "Join waitlist";
      }
    }
  });
}
```

---

### 6.12 [MODIFY] [dashboard.css](file:///c:/Users/Fulfilled/dev/BusBoard/dashboard.css)
```css
/* ── BusBoard Dashboard Shared Styles ──────────────────────── */
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap');

*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

html {
  overscroll-behavior: none;
  background: var(--blue-50);
}

:root {
  --blue-50:  rgb(240, 246, 255);
  --blue-100: rgb(193, 232, 253);
  --blue-300: rgb(129, 168, 231);
  --blue-500: rgb(14,  96,  226);
  --blue-700: rgb(29,  78,  216);
  --blue-900: rgb(1,   27,  68);
  --white:    rgb(255, 255, 255);
  --gray-200: rgb(221, 221, 221);
  --gray-500: rgb(106, 106, 106);
  --gray-800: rgb(71,  71,  71);
}

/* ── Base ──────────────────────────────────────────────────── */
body {
  background: var(--blue-50);
  color: var(--blue-900);
  font-family: 'Space Grotesk', sans-serif;
  font-size: 14px;
  min-height: 100vh;
  overscroll-behavior: none;
}

/* ── Header ────────────────────────────────────────────────── */
header {
  background: var(--white);
  border-bottom: 1px solid var(--gray-200);
  padding: 0 32px;
  height: 58px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  position: sticky;
  top: 0;
  z-index: 10;
}

.logo {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  font-size: 17px;
  font-weight: 700;
  letter-spacing: -0.4px;
  color: var(--blue-900);
  text-decoration: none;
}

.logo .badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border-radius: 9px;
  background: var(--blue-900);
  color: var(--white);
  font-family: 'IBM Plex Mono', monospace;
  font-size: 12px;
  letter-spacing: 1px;
}

.header-nav {
  display: flex;
  align-items: center;
  gap: 10px;
}

/* ── Buttons ───────────────────────────────────────────────── */
.btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-family: 'IBM Plex Mono', monospace;
  font-weight: 500;
  padding: 7px 14px;
  border: 1px solid var(--gray-200);
  border-radius: 8px;
  text-decoration: none;
  color: var(--gray-500);
  background: var(--white);
  cursor: pointer;
  transition: background 0.15s, color 0.15s, border-color 0.15s;
}

.btn:hover {
  background: var(--blue-50);
  color: var(--blue-500);
  border-color: var(--blue-300);
}

.btn-primary {
  background: var(--blue-500);
  color: var(--white);
  border-color: var(--blue-500);
}

.btn-primary:hover {
  background: var(--blue-700);
  border-color: var(--blue-700);
  color: var(--white);
}

.live-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-family: 'IBM Plex Mono', monospace;
  font-size: 11px;
  color: var(--gray-500);
  padding: 5px 12px;
  border: 1px solid var(--gray-200);
  border-radius: 99px;
  background: var(--white);
}

.dot {
  width: 7px;
  height: 7px;
  background: #22c55e;
  border-radius: 50%;
  animation: blink 1.5s infinite;
}

@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.3; }
}

/* ── Main ──────────────────────────────────────────────────── */
main {
  max-width: 1160px;
  margin: 0 auto;
  padding: 36px 24px 60px;
}

.page-title {
  font-size: 24px;
  font-weight: 700;
  letter-spacing: -0.5px;
  margin-bottom: 4px;
  color: var(--blue-900);
}

.page-sub {
  font-size: 13px;
  color: var(--gray-500);
  margin-bottom: 32px;
}

/* ── Stats grid ────────────────────────────────────────────── */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
  margin-bottom: 28px;
}

.stat-card {
  background: var(--white);
  border: 1px solid var(--gray-200);
  border-radius: 14px;
  padding: 22px 24px;
}

.stat-label {
  font-size: 11px;
  font-family: 'IBM Plex Mono', monospace;
  text-transform: uppercase;
  letter-spacing: 0.8px;
  color: var(--gray-500);
  margin-bottom: 10px;
}

.stat-value {
  font-size: 34px;
  font-weight: 700;
  letter-spacing: -1.5px;
  color: var(--blue-900);
  line-height: 1;
}

.stat-value.accent { color: var(--blue-500); }

/* ── Card ──────────────────────────────────────────────────── */
.card {
  background: var(--white);
  border: 1px solid var(--gray-200);
  border-radius: 14px;
  overflow: hidden;
  margin-bottom: 20px;
}

.card-header {
  padding: 16px 24px;
  border-bottom: 1px solid var(--gray-200);
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: var(--blue-50);
}

.card-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--blue-900);
}

/* ── Table ─────────────────────────────────────────────────── */
table {
  width: 100%;
  border-collapse: collapse;
}

thead th {
  font-family: 'IBM Plex Mono', monospace;
  font-size: 11px;
  font-weight: 600;
  color: var(--gray-500);
  text-transform: uppercase;
  letter-spacing: 0.8px;
  padding: 10px 24px;
  text-align: left;
  background: var(--blue-50);
  border-bottom: 1px solid var(--gray-200);
}

tbody tr {
  border-bottom: 1px solid var(--gray-200);
  transition: background 0.1s;
}

tbody tr:last-child { border-bottom: none; }
tbody tr:hover { background: var(--blue-50); }

tbody td {
  padding: 13px 24px;
  font-size: 13px;
  color: var(--gray-800);
  font-family: 'IBM Plex Mono', monospace;
}

/* ── Route tag ─────────────────────────────────────────────── */
.tag {
  background: var(--blue-100);
  color: var(--blue-700);
  border: 1px solid var(--blue-300);
  padding: 3px 10px;
  border-radius: 5px;
  font-size: 11px;
  font-weight: 600;
  font-family: 'IBM Plex Mono', monospace;
  letter-spacing: 0.4px;
  white-space: nowrap;
}

.muted {
  color: var(--gray-500) !important;
  font-size: 12px !important;
}

.empty {
  text-align: center;
  padding: 56px;
  color: var(--gray-500);
}

/* ── Responsive ────────────────────────────────────────────── */
@media (max-width: 768px) {
  .stats-grid { grid-template-columns: repeat(2, 1fr); }
  main { padding: 24px 16px; }
  header { padding: 0 16px; }
}
```

---

## 7. How to Setup and Run the Project

Follow these steps to spin up the project and connect it to a Meta WhatsApp sandbox.

### 7.1 Local Initialization
```bash
# 1. Clone & enter workspace
git clone https://github.com/x15o3i/BusBoard.git
cd BusBoard

# 2. Create virtual environment
python -m venv .venv

# 3. Activate virtual environment
# On Windows PowerShell:
.venv\Scripts\Activate.ps1
# On Linux / macOS:
source .venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Initialize the database schema & seed initial test route (CMS)
python -c "from database import init_db, seed_routes; init_db(); seed_routes()"

# 6. Fetch live routing matrices from ORS and populate all route offsets
# (Requires ORS_API_KEY inside config.py)
python setup_routes.py

# 7. Start the Flask application
python app.py
```

### 7.2 Webhook Tunneling
To allow Meta Cloud API to talk to your local Flask app:
```bash
# Expose Port 5000 to the internet
ngrok http 5000
```
Copy the forwarding URL (e.g., `https://<subdomain>.ngrok-free.dev`).
1. In Meta developer console, navigate to Webhooks.
2. Set Webhook Callback URL to: `https://<subdomain>.ngrok-free.dev/webhook`
3. Set Verify Token to: `busboard_verify_token` (as defined in `config.py`).
4. Subscribe to the `messages` event.

---

## 8. Technical Constraints & Design Rules

These constraints are critical and should never be broken during updates:
1. **Webhook Challenge Response:** The verification route `GET /webhook` must return the plain text challenge directly with status code `200`. Do not wrap it in JSON.
2. **15-Minute Expiry Window:** To maintain arrival accuracy, data queries in `get_recent_reports()` must filter out reports older than 15 minutes.
3. **UTC Timestamps:** All dates inside `busboard.db` must be written and evaluated using UTC timezone format (`datetime.utcnow()`). Do not mix local time structures inside the database.
4. **Single Route Source of Truth:** `resolve_route(from, to)` inside `bot.py` is the single resolver. Do not add routing rules inline in other text processing code blocks.
5. **SQLite for Local Dev:** Keep SQLite database implementation as the default to ensure zero-config setups.
6. **ORS Coordinates Alignment:** Stop spelling inside database seeding must always map exactly to coordinates declared inside `STOP_COORDINATES` in `bot.py`. Adding a new stop requires updates to both locations.

---

## 9. Known Limitations

* **Driving Time Discrepancy:** OpenRouteService returns standard driving estimates, which can be 10–20% faster than a large BRT bus in peak traffic.
* **Database Write Lock:** SQLite does not support high concurrent write rates. In a high-traffic production scenario, migrate connections in `database.py` to PostgreSQL/Supabase.
* **Ephemeral Deployments:** Standard SQLite databases do not persist on serverless platforms (Heroku free tier, Render free tier, Vercel). Deployment requires cloud SQL bindings.
* **Testing Sandbox limits:** A Meta WhatsApp test number is restricted to sending messages to a max of 5 verified phone numbers, requiring a verified business manager profile to scale up.
