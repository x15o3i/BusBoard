# BusBoard — Product Requirements Document

**Version:** 1.0
**Last updated:** June 2026
**Author:** Raphael
**Status:** Active development

---

## 1. Product Overview

BusBoard is a WhatsApp-based bus arrival estimation system for Lagos BRT commuters. Passengers crowdsource bus location data by texting a WhatsApp number when they board a bus. Other passengers waiting at stops can query the bot to get estimated arrival times for their stop — with no app download, no account, and no GPS hardware required.

**Stack:** Python · Flask · WhatsApp Cloud API (Meta) · OpenRouteService API · SQLite · ngrok (tunnel)

---

## 2. Problem Statement

Lagos BRT commuters have no reliable way to know when the next bus is arriving. There are no departure boards, no tracking apps, and no official real-time data. Commuters stand at stops for extended periods with zero information.

BusBoard solves this by turning passengers into data sources. When you board, you report. When you wait, you query. The more users, the more accurate the system becomes.

---

## 3. Current Architecture

```text
busboard/
├── app.py           # Flask app, webhook endpoints, dashboard route
├── bot.py           # Message parsing, command handling, ORS integration
├── database.py      # SQLite operations (init, seed, CRUD)
├── config.py        # Credentials (ACCESS_TOKEN, PHONE_NUMBER_ID, VERIFY_TOKEN, ORS_API_KEY)
├── setup_routes.py  # One-time script to seed route data via ORS API
├── busboard.db      # SQLite database (auto-created)
├── requirements.txt # flask, requests, gunicorn
└── Procfile         # gunicorn app:app
```

### Request Flow

```text
WhatsApp User
     │
     ▼
Meta Cloud API
     │  POST /webhook
     ▼
Flask (app.py)
     │  parse_message()
     ▼
bot.py → process_message()
     │
     ├─ "boarded ..."  → handle_board() → ORS API → log_report() → reply
     ├─ "routes"       → handle_routes() → get_all_routes() → reply
     ├─ "help"         → get_help() → reply
     └─ "[stop] [dest]"→ handle_query() → get_recent_reports() → reply
```

### Webhook Endpoints

| Method | Route | Purpose |
|--------|-------|---------|
| GET | `/webhook` | Meta verification handshake |
| POST | `/webhook` | Receive incoming WhatsApp messages |
| GET | `/dashboard` | Admin dashboard (HTML) |

---

## 4. Database Schema

### Table: `routes`
Stores stop data for all routes. Seeded by `setup_routes.py`.

```sql
CREATE TABLE routes (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    stop_name           TEXT NOT NULL,
    route               TEXT NOT NULL,
    order_index         INTEGER NOT NULL,
    minutes_from_start  INTEGER NOT NULL
);
```

| Column | Description |
|--------|-------------|
| stop_name | Name of the bus stop e.g. "Ojota" |
| route | Route identifier e.g. "IKORODU", "CMS", "IKEJA-FROM-IKORODU" |
| order_index | Position in route (0 = first stop) |
| minutes_from_start | ORS-computed drive time from route origin |

### Table: `reports`
Stores passenger boarding reports. Core data source for estimates.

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

| Column | Description |
|--------|-------------|
| sender | WhatsApp number of reporting passenger |
| from_stop | Stop where passenger boarded |
| to_stop | Destination (final stop of route) |
| route | Route identifier resolved at board time |
| travel_minutes | Real-time ORS travel time fetched at boarding |
| timestamp | UTC timestamp of report |

---

## 5. Current Routes

### Outbound (from Ikeja)

| Route ID | Stops |
|----------|-------|
| IKORODU | Ikeja → Ketu → Ojota → Mile 12 → Ikorodu |
| CMS | Ikeja → Oshodi → Mushin → Yaba → Ojuelegba → National Theatre → CMS |
| AYOBO | Ikeja → Agege → Ayobo |
| ABULE EGBA | Ikeja → Agege → Abule Egba |

### Return (to Ikeja)

| Route ID | Stops |
|----------|-------|
| IKEJA-FROM-IKORODU | Ikorodu → Mile 12 → Ojota → Ketu → Ikeja |
| IKEJA-FROM-CMS | CMS → National Theatre → Ojuelegba → Yaba → Mushin → Oshodi → Ikeja |
| IKEJA-FROM-AYOBO | Ayobo → Agege → Ikeja |
| IKEJA-FROM-ABULE EGBA | Abule Egba → Agege → Ikeja |

---

## 6. Bot Commands (Current)

| Input | Handler | Description |
|-------|---------|-------------|
| `boarded [stop] [destination]` | `handle_board()` | Log a bus departure. Calls ORS for real-time travel time. Returns next stop ETA + total travel time. |
| `[stop] [destination]` | `handle_query()` | Query next bus for a stop. Returns closest bus ETA. Shows 2nd bus if available. |
| `routes` | `handle_routes()` | Returns formatted list of all routes and stops. |
| `help` | `get_help()` | Returns command reference message. |

### Route Resolution Logic (`resolve_route`)
`resolve_route(from_stop, to_stop)` queries all routes in the DB, finds one where both stops exist and `from_stop.order_index < to_stop.order_index`. This handles two-way routing without requiring the user to type route IDs.

### Stop Suggestion Logic (`suggest_stop`)
When a stop name is unrecognised, `suggest_stop(input)` runs fuzzy matching:
1. Substring containment check
2. Character ratio match (≥ 0.6 threshold)

Returns up to 3 closest matches.

### Report Expiry
Reports older than 15 minutes are excluded from all queries via:
```sql
AND datetime(timestamp) >= datetime('now', '-15 minutes')
```

### Multi-Bus Handling
`handle_query` collects all valid candidates (buses not yet past the queried stop), sorts by `minutes_to_you`, returns the closest + second closest if available.

---

## 7. Key Functions Reference

### `bot.py`
| Function | Description |
|----------|-------------|
| `parse_message(data)` | Extracts sender number and text from raw Meta webhook payload |
| `send_message(to, message)` | Posts a WhatsApp text message via Meta Cloud API v18.0 |
| `get_realtime_travel(from_stop, to_stop)` | Calls ORS driving-car directions API, returns minutes |
| `resolve_route(from_stop, to_stop)` | Finds the correct route for a given stop pair |
| `suggest_stop(input_stop)` | Fuzzy matches input against all known stops |
| `handle_board(sender, parts)` | Processes boarding report, calls ORS, logs to DB |
| `handle_query(sender, parts)` | Processes arrival query, returns ETA from recent reports |
| `handle_routes()` | Formats and returns all routes and stops |
| `process_message(sender, text)` | Routes incoming message to correct handler |

### `database.py`
| Function | Description |
|----------|-------------|
| `init_db()` | Creates tables if they don't exist |
| `seed_routes()` | Seeds default route data (skips if already seeded) |
| `log_report(sender, from_stop, to_stop, route, travel_minutes)` | Inserts a new boarding report |
| `get_recent_reports(route)` | Returns all reports < 15 mins old for a route |
| `get_stop_minutes(stop_name, route)` | Returns minutes_from_start for a stop |
| `get_stop_order(stop_name, route)` | Returns order_index for a stop |
| `get_next_stop(stop_name, route)` | Returns (next_stop_name, minutes_to_next) |
| `get_all_routes()` | Returns all stops ordered by route and index |
| `get_all_stop_names()` | Returns deduplicated list of all stop names |
| `get_all_reports(limit)` | Returns most recent N reports for dashboard |
| `get_stats()` | Returns total_reports, last_hour, busiest_route, unique_users |
| `get_recent_user_report(sender)` | Returns most recent report by this sender < 10 mins ago |

---

## 8. Environment Variables / Config
Stored in `config.py` (not committed to git):
```python
ACCESS_TOKEN      # Meta permanent system user token
PHONE_NUMBER_ID   # WhatsApp test number ID: 1160009320527557
VERIFY_TOKEN      # Webhook verify string: "busboard_verify_token"
ORS_API_KEY       # OpenRouteService API key
```

---

## 9. Stop Coordinates Reference
Used in `STOP_COORDINATES` dict in `bot.py` for ORS calls:
```python
"Ikeja":            (3.3360, 6.5956)
"Ketu":             (3.3900, 6.5700)
"Ojota":            (3.3800, 6.5600)
"Mile 12":          (3.3900, 6.6000)
"Ikorodu":          (3.5200, 6.6100)
"Oshodi":           (3.3300, 6.5550)
"Mushin":           (3.3500, 6.5300)
"Yaba":             (3.3700, 6.5050)
"Ojuelegba":        (3.3583, 6.5022)
"National Theatre": (3.3750, 6.4969)
"CMS":              (3.3903, 6.4541)
"Agege":            (3.3100, 6.6200)
"Ayobo":            (3.2700, 6.6400)
"Abule Egba":       (3.2700, 6.6300)
```

---

## 10. Planned Features (Backlog)

### P1 — High Priority

#### 10.1 Fare Estimator
**Command:** `fare [stop] [destination]`
**Logic:** Return estimated BRT fare based on number of stops between origin and destination. Use a base fare + per-stop increment.
**Acceptance criteria:**
- Responds to `fare ikeja ikorodu` with a naira estimate
- Returns error if stop or route unrecognised
- Fare data is hardcoded initially (no external API)

#### 10.2 Peak Hour Warnings
**Trigger:** Automatically appended to query responses during peak windows (6:30–9:00am, 4:30–7:30pm weekdays)
**Logic:** Detect current UTC+1 time. If within peak window, append a warning line to the ETA response.
**Acceptance criteria:**
- Peak window is configurable as constants, not hardcoded strings
- Warning only appears on query responses, not boarding confirmations

#### 10.3 Admin Dashboard — Auto Refresh + Route Filter
**Current:** Dashboard refreshes every 30 seconds, shows all reports.
**Enhancement:** Add a route filter dropdown. Clicking a route filters the reports table to that route only.
**Acceptance criteria:**
- Filter works client-side (no page reload)
- "All routes" option resets filter
- Active filter persists across auto-refreshes

### P2 — Medium Priority

#### 10.4 Weekly Summary Report
**Trigger:** Every Monday 8am WAT, send a WhatsApp message to a configured admin number.
**Content:** Top 3 busiest routes, total reports last 7 days, unique users, peak day and hour.
**Implementation:** Use Python `schedule` library or a cron-triggered Flask endpoint.
**Acceptance criteria:**
- Summary is generated from DB data, not hardcoded
- Admin number is set in `config.py`
- Does not interfere with normal webhook operation

#### 10.5 Onboarding Flow for New Users
**Trigger:** First message from a number not seen before in `reports` or any prior interaction log.
**Response:** Send a short welcome message before processing their command.
**Acceptance criteria:**
- Only triggers on genuinely first contact (check by sender number)
- Does not block or delay command processing
- Onboarding message includes one example command

### P3 — Future

#### 10.6 Multiple City Support
- Abstract route data to support a `city` field in the routes table
- Allow `setup_routes.py` to accept a city parameter
- Bot detects city from user's area code or explicit "city: lagos" prefix

#### 10.7 Cowry/TAP API Integration
- If Touch and Pay API access is obtained, replace ORS estimates with real GPS bus locations
- ORS remains as fallback when GPS data is unavailable or stale

---

## 11. Technical Constraints — DO NOT VIOLATE

These are non-negotiable constraints the agent must respect:
1. **Do not change the webhook verification logic** in `app.py`. Meta requires exact challenge-response behaviour.
2. **Do not change the Meta API version** from `v18.0` in `send_message()` without testing.
3. **Do not remove the 15-minute expiry filter** from `get_recent_reports()`. Stale data breaks ETA accuracy.
4. **Do not replace SQLite with another DB** without updating all connection handling — SQLite is intentional for zero-config deployment.
5. **Do not rename `config.py` or move credentials** — the file is gitignored and referenced directly.
6. **Do not add new pip packages** without updating `requirements.txt`.
7. **`setup_routes.py` is a one-time seed script** — do not call it from `app.py` or `bot.py`.
8. **`resolve_route()` must remain the single source of truth** for route resolution. Do not add route logic inline in handlers.
9. **All timestamps in the DB are UTC** — use `datetime.utcnow()` consistently. Do not mix with local time.
10. **The `STOP_COORDINATES` dict in `bot.py` must stay in sync with routes in the DB.** Any new stop added to `setup_routes.py` must also be added to `STOP_COORDINATES`.

---

## 12. Running the Project

```bash
# Install dependencies
pip install -r requirements.txt --break-system-packages

# Initialise DB and seed routes
python3 -c "from database import init_db, seed_routes; init_db(); seed_routes()"
python3 setup_routes.py

# Start Flask
python3 app.py

# In a second terminal — expose webhook
ngrok http --domain=pterodactylid-superconformably-duane.ngrok-free.dev 5000
```

**Meta webhook URL:**
`https://pterodactylid-superconformably-duane.ngrok-free.dev/webhook`

**Admin dashboard:**
`http://127.0.0.1:5000/dashboard`

---

## 13. Known Limitations

| Limitation | Impact | Workaround |
|------------|--------|------------|
| ORS uses driving times, not bus times | Estimates ~10-20% faster than actual | Monitored; will improve with real GPS data |
| No persistent user sessions | Can't support multi-step conversations | All commands are single-turn by design |
| ngrok domain requires laptop to be on | Bot goes offline when machine sleeps | Use a static domain; plan server deployment post-graduation |
| Meta test number limited to 5 recipients | Can't onboard more test users freely | Move to production number requires Meta Business verification |
| SQLite write locking under high concurrency | Could fail if many users report simultaneously | Acceptable at current scale; migrate to Postgres at production load |
