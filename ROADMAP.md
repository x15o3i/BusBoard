# BusBoard — Strategic Roadmap & Improvement Specifications

**Internal Milestone:** Version 1.0.0 (Baseline Established)  
**Status:** V1 Completed & Operational · V1.1+ Backlog Defined  
**Last Updated:** September 2026  
**Target Market:** Lagos BRT Commuters & Mass Transit Corridors (Lagos, Nigeria)

---

## 1. Version 1 Baseline (Accomplished Architecture & Features)

BusBoard Version 1 has established a production-ready, crowd-sourced transit platform operating over the WhatsApp Cloud API and PostgreSQL. All scattered root files have been reorganized into a standardized package architecture, the offline SQLite database has been completely removed, and comprehensive administrative dashboards have been implemented.

### Summary of Completed V1 Capabilities:
1. **Modular Architecture**:
   - Organized application package in [`src/busboard/`](file:///home/th3mw/DEV/BusBoard/src/busboard) (`__init__.py`, `bot.py`, `database.py`, `config.py`).
   - Maintained root entrypoint proxies ([`app.py`](file:///home/th3mw/DEV/BusBoard/app.py), [`bot.py`](file:///home/th3mw/DEV/BusBoard/bot.py), [`config.py`](file:///home/th3mw/DEV/BusBoard/config.py), [`database.py`](file:///home/th3mw/DEV/BusBoard/database.py)) for zero-downtime deployment compatibility across Gunicorn (`Procfile`) and Vercel (`vercel.json`).
2. **Pure PostgreSQL Database (Neon DB)**:
   - Completely purged offline SQLite file (`busboard.db`) and removed all `sqlite3` code.
   - Standardized on remote PostgreSQL with parameterized queries (`%s`), automated schema migrations (`init_db()`), and 36 pre-seeded route stops across Lagos corridors (`seed_routes()`).
3. **Dedicated Admin Authentication**:
   - Custom-branded login portal ([`templates/login.html`](file:///home/th3mw/DEV/BusBoard/templates/login.html)) with session management, safe redirect validation, and `/logout`.
   - Dual-mode authentication in `@requires_auth`: Browser visits receive modern HTML login redirects, while automated API scripts and cURL retain HTTP Basic Auth headers.
4. **Three Dedicated Admin Dashboards**:
   - **Live Reports Tracker** (`/dashboard`): Real-time bus crowd and movement tracking with auto-refreshing background polling and client-side corridor filtering.
   - **Waitlist Management** (`/waitlist-dashboard`): Early access commuter registrations, CSV export, and single-click asynchronous row deletion.
   - **WhatsApp Message Request Logs** (`/messages`): Real-time telemetry capturing all inbound commuter queries, classified intents, generated replies, Meta delivery statuses, interactive raw JSON payload inspector modal, and CSV export.
5. **Conversational Engine & Transit Logic**:
   - Natural language parser handling crowd reports (`boarded`), next bus queries (`[origin] [dest]`), fare estimations (`fare`), corridor listings (`routes`), onboarding welcomes, and peak-hour surge warnings (WAT 6:30–9:00 AM & 4:30–7:30 PM).
6. **Meta Compliance**:
   - Live endpoints for Privacy Policy (`/privacy`) and Data Deletion Instructions (`/delete-data`), plus in-chat deletion (`delete my data`) permanently wiping commuter records.
7. **Automated Test Suite**:
   - 38 comprehensive unit and integration tests in [`tests/`](file:///home/th3mw/DEV/BusBoard/tests) validating bot parsing, fare calculation, extrapolation math, webhooks, auth redirects, and dashboard APIs.

---

## 2. Proposed Roadmap & Suggestions (Ordered by Priority)

The following improvements are ranked in their recommended execution order to maximize system reliability, developer efficiency, and rider engagement.

```text
┌────────────────────────────────────────────────────────────────────────┐
│ Phase 1: Performance & Infrastructure Hardening (COMPLETED)            │
│ ├─ [x] 1.1 Database Connection Pooling (psycopg2.pool)                 │
│ ├─ [x] 1.2 System Healthcheck & Uptime Telemetry (/healthz)            │
│ └─ [x] 1.3 Rate Limiting & Brute-Force Protection (Flask-Limiter)       │
├────────────────────────────────────────────────────────────────────────┤
│ Phase 2: Administrative Productivity & Testing Tools                   │
│ ├─ 2.1 In-Dashboard WhatsApp Message Simulator (/messages)             │
│ ├─ 2.2 Scheduled Weekly Digest & Corridor Analytics via WhatsApp       │
│ └─ [x] 2.3 Direct Admin Broadcast & Commuter Notification Tool         │
├────────────────────────────────────────────────────────────────────────┤
│ Phase 3: Commuter Experience & WhatsApp Conversational Upgrades        │
│ ├─ 3.1 WhatsApp Interactive Quick-Reply Buttons                        │
│ ├─ 3.2 WhatsApp Live Location (GPS Pin Drop) Auto-Stop Snapping        │
│ └─ 3.3 Lagos Slang & Colloquial Stop Aliases                            │
├────────────────────────────────────────────────────────────────────────┤
│ Phase 4: Platform Scale & Ecosystem Expansion                          │
│ ├─ 4.1 Touch and Pay (Cowry Card) Telemetry Integration                │
│ ├─ 4.2 Multi-City / Multi-Terminal Schema Abstraction                  │
│ └─ 4.3 Commuter Gamification & Community Scout Karma                   │
└────────────────────────────────────────────────────────────────────────┘
```

---

### Phase 1: Performance & Infrastructure Hardening (COMPLETED)

#### 1.1 Database Connection Pooling (`psycopg2.pool.ThreadedConnectionPool`) — [COMPLETED]
* **Objective**: Replace per-request `psycopg2.connect()` invocations with a persistent connection pool.
* **Why**: Establishing an SSL TCP connection to remote Neon PostgreSQL on every incoming webhook and 5-second dashboard poll adds ~200–350ms of network handshake overhead. A connection pool reuses warm connections, cutting DB latency down to ~15ms.
* **Technical Plan**:
  - Initialize a `ThreadedConnectionPool(minconn=2, maxconn=10)` in `src/busboard/database.py`.
  - Use a Python context manager (`@contextmanager def get_db_cursor()`) that checks out a connection and guarantees return to the pool in a `finally` block.

#### 1.2 System Healthcheck & Monitoring Endpoint (`/healthz`) — [COMPLETED]
* **Objective**: Add an unauthenticated, lightweight status endpoint returning JSON telemetry.
* **Why**: Enables external monitoring services (BetterStack, UptimeRobot, Render/Vercel health checks) to detect database stalls or credential misconfigurations before users notice.
* **Response Contract**:
  ```json
  {
    "status": "healthy",
    "timestamp": "2026-09-18T12:00:00Z",
    "database": {"connected": true, "latency_ms": 14},
    "meta_api": {"configured": true, "phone_number_id": "1160009320527557"},
    "openrouteservice": {"configured": true}
  }
  ```

#### 1.3 Rate Limiting & Brute-Force Protection (`Flask-Limiter`) — [COMPLETED]
* **Objective**: Protect sensitive endpoints from brute-force attacks and abuse.
* **Endpoints to Guard**:
  - `/login`: Max 5 attempts per minute per IP.
  - `/waitlist`: Max 10 submissions per hour per IP.
  - `/webhook`: Meta webhook endpoint remains unthrottled or whitelisted for Meta IP ranges.
* **Storage**: In-memory storage for single instance, or Redis for distributed deployments.

---

### Phase 2: Administrative Productivity & Testing Tools

#### 2.1 In-Dashboard WhatsApp Message Simulator (`/messages`)
* **Objective**: Build an interactive developer testing widget directly into the WhatsApp Logs dashboard.
* **Why**: Currently, testing bot responses requires sending live WhatsApp messages from a verified physical phone, which consumes Meta Cloud API quotas and is slow.
* **Features**:
  - A slide-out panel on `/messages` allowing admins to select or type a mock phone number and message body (e.g. `"fare ikeja cms"`).
  - Simulates the full `POST /webhook` pipeline: parser ➔ intent classification ➔ response generator ➔ database logger.
  - Displays the resulting bot text and telemetry without calling Meta's external outbound API.

#### 2.2 Scheduled Weekly Digest & Corridor Analytics via WhatsApp (PRD §10.4)
* **Objective**: Automatically compile and text a weekly performance summary to the admin phone number every Monday at 8:00 AM WAT.
* **Content**:
  - Total passenger boarding reports logged over the past 7 days.
  - Top 3 busiest Lagos corridors (e.g. Ikorodu, CMS, Oshodi).
  - Peak reporting day and hour.
  - Number of new waitlist registrations.
* **Implementation**: A cron-triggered authenticated endpoint (`POST /api/cron/weekly-digest` via Vercel Cron or GitHub Actions) that queries PostgreSQL and sends the digest via `send_message()`.

#### 2.3 Direct Admin Broadcast & Commuter Notification Tool
* **Objective**: Allow admins to dispatch broadcast alerts from the dashboard to waitlist members or recent commuters.
* **Use Cases**:
  - Alert riders about major corridor disruptions (e.g. Third Mainland Bridge maintenance).
  - Invite waitlisted commuters to exclusive beta testing groups.

---

### Phase 3: Commuter Experience & WhatsApp Conversational Upgrades

#### 3.1 WhatsApp Interactive Quick-Reply Buttons
* **Objective**: Upgrade from plain text to WhatsApp Interactive Messages with clickable buttons.
* **Why**: Typing full commands on mobile keyboards is friction-heavy for commuters on crowded buses.
* **Specification**:
  - When a user sends `"hi"`, `"help"`, or enters a corridor, provide 3 quick-reply buttons:
    - `[📍 Next Bus]`
    - `[🎟️ Check Fare]`
    - `[🗺️ All Routes]`
  - Clicking a button triggers the corresponding intent instantly.

#### 3.2 WhatsApp Live Location (GPS Pin Drop) Auto-Stop Snapping
* **Objective**: Allow commuters waiting at bus stops to share their WhatsApp location pin.
* **Why**: Eliminates typing stop names and removes spelling ambiguities.
* **Implementation**:
  - Meta webhook delivers `type: "location"` containing `latitude` and `longitude`.
  - Calculate Haversine distance from the user coordinates to all entries in `STOP_COORDINATES`.
  - Snap user to the closest stop within 800 meters (e.g. "You are near *Ojota Bus Stop*").
  - Immediately return arriving bus ETAs for that stop.

#### 3.3 Lagos Slang & Colloquial Stop Aliases
* **Objective**: Enhance route matching with everyday Lagos transit colloquialisms.
* **Dictionary Mappings**:
  - `"Ikeja Along"` ➔ `Ikeja`
  - `"Under Bridge"` / `"Underbridge"` ➔ `Oshodi`
  - `"Toll Gate"` / `"Tollgate"` ➔ `Ketu`
  - `"Palmgrove"` / `"Onipanu"` ➔ `Ojuelegba/Yaba` corridor
  - `"CMS Park"` / `"Marina"` ➔ `CMS`
* **Implementation**: Add an alias normalization table in `src/busboard/bot.py` prior to stop resolution.

---

### Phase 4: Platform Scale & Ecosystem Expansion

#### 4.1 Touch and Pay (Cowry Card) Telemetry Integration
* **Objective**: Ingest official Cowry card tap-in / tap-out data if API partnership is secured.
* **Why**: Supplements crowd-sourced boarding reports with official LAMATA automated passenger count (APC) telemetry.

#### 4.2 Multi-City / Multi-Terminal Schema Abstraction
* **Objective**: Add `city` and `transit_system` columns to the `routes` schema (e.g. Abuja BRT, Ibadan Bus Network).

#### 4.3 Commuter Gamification & Community Scout Karma
* **Objective**: Reward commuters who frequently report bus boardings.
* **Features**:
  - Track report counts per sender ID.
  - Return recognition flair: `"⭐ Top Scout (15 reports this week!)"`.
  - Partner with local businesses or airtime providers for commuter incentives.

---

## 3. Maintenance & Architecture Guidelines

1. **Database Connection Safety**: Always use parameterized queries (`%s`). Never concatenate raw strings into SQL statements.
2. **Meta Webhook Integrity**: Keep `POST /webhook` execution non-blocking. Always return HTTP 200 within 3 seconds to avoid Meta retrying webhook deliveries.
3. **Timestamp Consistency**: Store all database timestamps in UTC (`CURRENT_TIMESTAMP`). Format to West Africa Time (WAT = UTC+1) only at presentation layer.
4. **Backward Compatibility**: Preserve root proxy files (`app.py`, `config.py`, `bot.py`, `database.py`) to satisfy external deployment environments.
