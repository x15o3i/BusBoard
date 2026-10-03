# BusBoard — Change Log & Architecture History

This document tracks all changes, refactorings, structural evolutions, and architectural decisions in the BusBoard repository.

---

## 📌 [Version 1.0.0] — September 2026 (Baseline Established)

The repository has reached **Version 1.0.0**. For future suggestions, feature enhancements, and technical specifications organized in recommended priority order, see [`ROADMAP.md`](file:///c:/Users/Fulfilled/dev/BusBoard/ROADMAP.md).

---

## 🚀 Recent Milestones & Updates

### 🛡️ Phase 1.3: Rate Limiting & Brute-Force Protection (`Flask-Limiter`)
* **Endpoint Protection & Throttling**:
  * Integrated `Flask-Limiter` with in-memory storage into the application factory in [`src/busboard/__init__.py`](file:///home/th3mw/DEV/BusBoard/src/busboard/__init__.py).
  * Protected `POST /login` with a strict brute-force ceiling of 5 attempts per minute per IP.
  * Throttled `POST /waitlist` to 10 submissions per hour per IP to prevent spam entries.
  * Explicitly decorated Meta WhatsApp webhooks (`GET /webhook` and `POST /webhook`) with `@limiter.exempt` to prevent dropped messages or webhook retries.
  * Added unified `429 Too Many Requests` error handler returning structured JSON for API/waitlist clients and user-friendly error banners on login pages.
  * Created dedicated test suite in [`tests/test_rate_limit.py`](file:///home/th3mw/DEV/BusBoard/tests/test_rate_limit.py).

### 🩺 Phase 1.2: System Healthcheck & Telemetry Endpoint (`/healthz`)
* **Uptime & Healthcheck Telemetry (`/healthz`)**:
  * Added unauthenticated JSON status endpoint `GET /healthz` in [`src/busboard/__init__.py`](file:///home/th3mw/DEV/BusBoard/src/busboard/__init__.py).
  * Executes a live database probe (`SELECT 1`) via pooled connection and measures round-trip latency in milliseconds.
  * Inspects configuration readiness for Meta WhatsApp Cloud API (`phone_number_id`, `access_token`, `verify_token`) and OpenRouteService (`ORS_API_KEY`).
  * Returns structured JSON with overall status (`healthy`, `degraded`, or `unhealthy`), ISO-8601 UTC timestamp, DB latency/pool stats, and HTTP 200/503 response codes.
  * Added automated integration test in [`tests/test_app.py`](file:///home/th3mw/DEV/BusBoard/tests/test_app.py).

### ⚡ Phase 1.1: Database Connection Pooling (`ThreadedConnectionPool`)
* **Persistent Connection Pooling**:
  * Implemented `psycopg2.pool.ThreadedConnectionPool` (minconn=2, maxconn=10) with thread-safe singleton lifecycle in [`src/busboard/database.py`](file:///home/th3mw/DEV/BusBoard/src/busboard/database.py).
  * Added `PooledConnectionWrapper` to intercept `.close()`, returning connections safely back to the pool via `putconn` with uncommitted transaction rollbacks rather than severing TCP/SSL sockets.
  * Introduced `@contextmanager def get_db_connection()` and `@contextmanager def get_db_cursor(commit=False)` with automatic checkout, release, and exception rollback.
  * Preserved local SQLite adapter fallback with full context manager compliance (`__enter__`, `__exit__`).
  * Added unit test suite in [`tests/test_database.py`](file:///home/th3mw/DEV/BusBoard/tests/test_database.py).


### 📢 Milestone: WhatsApp Broadcast Announcement Dashboard & API
* **Dedicated Admin Broadcast Dashboard (`/broadcast`)**:
  * Created [`templates/broadcast.html`](file:///c:/Users/Fulfilled/dev/BusBoard/templates/broadcast.html) featuring:
    * **Live WhatsApp Mobile Preview Bubble**: Real-time rendering showing exact layout, linebreaks, emojis, and formatting (*bold*, _italic_) as seen on commuter devices.
    * **Audience Selector Cards**:
      * *Active Users (Last 24 Hours)*: Free-form text compliant with Meta's 24-hour service window (zero policy rejections).
      * *All Historical Users*: Delivery across all recorded user contacts.
      * *Specific Phone Numbers (Test Mode)*: Allows sending test announcements to developer/admin numbers before full rollout.
    * **Starter Template Chips**: One-click quick text for Corridor Delay Alerts, Fare Update Notices, New Route Announcements, and System Maintenance.
    * **Confirmation Modal**: Interactive safety modal with live recipient count to prevent accidental broadcast dispatches.
    * **Delivery Breakdown Alert**: Live progress feedback showing successful deliveries vs failures with error diagnostics.
* **Backend Dispatch Engine & Rate Limiting**:
  * Implemented `send_broadcast(recipients, message_text)` in [`src/busboard/bot.py`](file:///c:/Users/Fulfilled/dev/BusBoard/src/busboard/bot.py) with 50ms sequential pacing to adhere to Meta Cloud API rate limits.
  * Added `get_broadcast_recipients(window_hours=24)` and `get_broadcast_stats()` in [`src/busboard/database.py`](file:///c:/Users/Fulfilled/dev/BusBoard/src/busboard/database.py).
  * Automatically records all outbound broadcast dispatches in `message_logs` tagged with `intent: 'broadcast'` for full auditability.
* **Flask Endpoints & Unified Navigation**:
  * Added `GET /broadcast`, `GET /api/broadcast-stats`, and `POST /api/broadcast` in [`src/busboard/__init__.py`](file:///c:/Users/Fulfilled/dev/BusBoard/src/busboard/__init__.py).
  * Added **Broadcast** navigation tab across [`templates/dashboard.html`](file:///c:/Users/Fulfilled/dev/BusBoard/templates/dashboard.html), [`templates/waitlist_dashboard.html`](file:///c:/Users/Fulfilled/dev/BusBoard/templates/waitlist_dashboard.html), [`templates/message_logs.html`](file:///c:/Users/Fulfilled/dev/BusBoard/templates/message_logs.html), and [`templates/broadcast.html`](file:///c:/Users/Fulfilled/dev/BusBoard/templates/broadcast.html).
* **Test Suite Expansion**:
  * Added 5 integration tests in [`tests/test_app.py`](file:///c:/Users/Fulfilled/dev/BusBoard/tests/test_app.py) verifying unauthorized redirects, authenticated view access, recipient stats API, empty message validation, and mock broadcast dispatch.

---

### 🛡️ Milestone: Local Development Resilience & Resilient SQLite Dual-Mode Adapter
* **Modular Package Config**:
  * Created [`src/busboard/config.py`](file:///c:/Users/Fulfilled/dev/BusBoard/src/busboard/config.py) to encapsulate environment variable loading for the package.
  * Updated [`.gitignore`](file:///c:/Users/Fulfilled/dev/BusBoard/.gitignore) with `!src/busboard/config.py` so package configuration is tracked while root secret files remain protected.
* **Resilient Dual-Mode Database Adapter**:
  * Implemented `SQLiteConnectionWrapper` and `SQLiteCursorWrapper` in [`src/busboard/database.py`](file:///c:/Users/Fulfilled/dev/BusBoard/src/busboard/database.py).
  * Automatically maps PostgreSQL `%s` placeholders, `SERIAL PRIMARY KEY`, `TIMESTAMP`, `ILIKE`, and `RETURNING id` queries to SQLite when PostgreSQL/Neon DB is unreachable locally or running offline.
  * Added a single-notice fallback logger (`_fallback_logged`) preventing console log spam during local execution and automated test runs.
* **HTTP & Routing Polish**:
  * Added dedicated `@app.route("/favicon.ico")` returning `204 No Content` to keep server console logs clean.

---

### 🎨 Milestone: Template Syntax Optimization & IDE Compatibility
* **Standardized HTML5 Data Attributes**:
  * Refactored inline Jinja2 expressions inside HTML event attributes (`onclick="deleteEntry({{ ... }})"`, `onclick="viewPayload({{ ... }})"`) in [`templates/message_logs.html`](file:///c:/Users/Fulfilled/dev/BusBoard/templates/message_logs.html) and [`templates/waitlist_dashboard.html`](file:///c:/Users/Fulfilled/dev/BusBoard/templates/waitlist_dashboard.html).
  * Converted to clean HTML5 `data-*` attributes (`data-payload`, `data-id`, `data-sender`, `data-contact`) paired with unobtrusive JS helper functions (`openPayloadModal`, `deleteLogBtn`, `deleteEntryBtn`), eliminating 12 IDE/linter syntax warnings.

---

### 👋 Milestone: First-Time User Onboarding & Bot Overview
* **First-Message User Tracking**:
  * Added `users` table (`sender`, `first_seen`) tracking first contact across all interaction types.
  * Implemented `has_seen_user(sender)` and `mark_user_seen(sender)` in [`src/busboard/database.py`](file:///c:/Users/Fulfilled/dev/BusBoard/src/busboard/database.py).
* **Onboarding Experience**:
  * New users who send greetings (`hi`, `hello`, `start`, `help`) receive a friendly welcome guide explaining how BusBoard works and listing core commands.
  * New users who send direct commands/queries (`ojota ikorodu`, `fare ...`, `boarded ...`) receive a welcome banner followed immediately by their query result.
  * Subsequent messages from existing users receive clean, direct responses without repeating onboarding headers.
* **Comprehensive Help Command**:
  * Enhanced `get_help()` in [`src/busboard/bot.py`](file:///c:/Users/Fulfilled/dev/BusBoard/src/busboard/bot.py) with a clear explanation of BusBoard's crowd-sourced ETA mechanism and updated command list.

---

### 📊 Milestone: WhatsApp Message Request Log Collection Dashboard
* **Database Schema Migration (`message_logs`)**:
  * Added `message_logs` table with fields `id`, `sender`, `message_text`, `intent`, `reply_text`, `status`, `meta_message_id`, `raw_payload`, and `created_at`.
  * Added performance indexes on `created_at DESC`, `sender`, and `intent`.
  * Implemented data access queries in [`src/busboard/database.py`](file:///c:/Users/Fulfilled/dev/BusBoard/src/busboard/database.py): `log_message_request`, `get_message_logs`, `get_message_logs_stats`, `delete_message_log`, and `get_all_message_logs_csv`.
* **Intent Classification & Webhook Instrumentation**:
  * Implemented `classify_intent()` in [`src/busboard/bot.py`](file:///c:/Users/Fulfilled/dev/BusBoard/src/busboard/bot.py) categorizing requests into `boarded`, `eta_query`, `fare`, `routes`, `help`, `delete_data`, `broadcast`, and `unrecognized`.
  * Instrumented `POST /webhook` in [`src/busboard/__init__.py`](file:///c:/Users/Fulfilled/dev/BusBoard/src/busboard/__init__.py) to capture every inbound commuter request, intent, bot reply, Meta delivery response, and raw JSON payload defensively without blocking webhook handshakes.
* **Dedicated Admin Dashboard (`/messages` & `/message-logs`)**:
  * Created [`templates/message_logs.html`](file:///c:/Users/Fulfilled/dev/BusBoard/templates/message_logs.html) with real-time stat cards (Total Messages, Last Hour, Unique Senders, Top Intent).
  * Added real-time search by phone number or keyword, and filter by intent category.
  * Added interactive raw Webhook JSON modal inspector (`{ } JSON`).
  * Added asynchronous entry deletion (`POST /messages/delete/<id>`) and CSV export (`GET /messages/export`).
  * Integrated 6-second live polling (`GET /api/message-logs`) for real-time log collection.

---

### 🔐 Milestone: Dashboard Enhancements, Dedicated Login Page & Waitlist Deletion
* **Dedicated `/login` Page**:
  * Implemented [`templates/login.html`](file:///c:/Users/Fulfilled/dev/BusBoard/templates/login.html) styled with BusBoard's design palette (`--blue-900`, `Space Grotesk`, `BB` brand badge).
  * Replaced browser HTTP Basic Auth popups for browser visitors with session-based authentication.
  * Added secure redirect handling (`next` parameter) preventing open redirect exploits.
  * Added `/logout` route clearing the session and returning to `/login`.
  * Preserved HTTP Basic Auth header support for external API clients, curl, and automated tests.
* **Waitlist Entry Deletion**:
  * Updated [`src/busboard/database.py`](file:///c:/Users/Fulfilled/dev/BusBoard/src/busboard/database.py) to return `id` in `get_waitlist_entries()`.
  * Added `delete_waitlist_entry(entry_id)` query executing `DELETE FROM waitlist WHERE id = %s`.
  * Created authenticated endpoint `POST /waitlist/delete/<int:entry_id>` with dynamic table row removal.
* **Dashboard CSS Fix & UI Refinements**:
  * Resolved CSS parsing bug in [`static/css/dashboard.css`](file:///c:/Users/Fulfilled/dev/BusBoard/static/css/dashboard.css) caused by an unclosed `.btn:hover` block.
  * Added responsive `.table-responsive` containers preventing desktop clipping and enabling smooth touch scrolling on mobile devices.

---

### 🏛️ Milestone: Codebase Modularization & Architecture Standardization
* **Created `src/busboard/` Application Package**:
  * [`src/busboard/__init__.py`](file:///c:/Users/Fulfilled/dev/BusBoard/src/busboard/__init__.py): Application factory pattern (`create_app()`) registering webhooks, landing page, waitlist API, compliance pages, broadcast tools, and admin dashboards.
  * [`src/busboard/bot.py`](file:///c:/Users/Fulfilled/dev/BusBoard/src/busboard/bot.py): WhatsApp conversational parser, broadcast dispatcher, intent handlers, fare estimation, peak-hour calculations, and OpenRouteService (ORS) API integrations.
  * [`src/busboard/database.py`](file:///c:/Users/Fulfilled/dev/BusBoard/src/busboard/database.py): PostgreSQL persistence layer with local SQLite compatibility wrapper.
  * [`src/busboard/config.py`](file:///c:/Users/Fulfilled/dev/BusBoard/src/busboard/config.py): Centralized environment variable loader.
* **Root Entrypoint Proxies**:
  * Maintained root [`app.py`](file:///c:/Users/Fulfilled/dev/BusBoard/app.py) exporting `app = create_app()`, ensuring zero disruption for Gunicorn (`Procfile`), Vercel (`vercel.json`), and local execution (`python app.py`).
  * Maintained root [`config.py`](file:///c:/Users/Fulfilled/dev/BusBoard/config.py), [`database.py`](file:///c:/Users/Fulfilled/dev/BusBoard/database.py), and [`bot.py`](file:///c:/Users/Fulfilled/dev/BusBoard/bot.py) proxies for backward compatibility.
* **Templates & Static Assets Extraction**:
  * Extracted all raw inline HTML strings in `app.py` into dedicated Jinja2 templates under [`templates/`](file:///c:/Users/Fulfilled/dev/BusBoard/templates).
  * Organized static files under [`static/css/`](file:///c:/Users/Fulfilled/dev/BusBoard/static/css) and [`static/js/`](file:///c:/Users/Fulfilled/dev/BusBoard/static/js).
* **Automated Testing Suite (`tests/`)**:
  * Built complete test suite across [`tests/test_bot.py`](file:///c:/Users/Fulfilled/dev/BusBoard/tests/test_bot.py) and [`tests/test_app.py`](file:///c:/Users/Fulfilled/dev/BusBoard/tests/test_app.py) covering 44 unit and integration test cases.

---

## 📁 File Movement & Mapping Table

| Original Path | New Path | Description |
| :--- | :--- | :--- |
| `app.py` | [`src/busboard/__init__.py`](file:///c:/Users/Fulfilled/dev/BusBoard/src/busboard/__init__.py) + [`app.py`](file:///c:/Users/Fulfilled/dev/BusBoard/app.py) | Application factory and root proxy entrypoint |
| `bot.py` | [`src/busboard/bot.py`](file:///c:/Users/Fulfilled/dev/BusBoard/src/busboard/bot.py) + [`bot.py`](file:///c:/Users/Fulfilled/dev/BusBoard/bot.py) | Conversational & broadcast engine and root proxy |
| `database.py` | [`src/busboard/database.py`](file:///c:/Users/Fulfilled/dev/BusBoard/src/busboard/database.py) + [`database.py`](file:///c:/Users/Fulfilled/dev/BusBoard/database.py) | PostgreSQL / SQLite dual-mode persistence and root proxy |
| `config.py` | [`src/busboard/config.py`](file:///c:/Users/Fulfilled/dev/BusBoard/src/busboard/config.py) + [`config.py`](file:///c:/Users/Fulfilled/dev/BusBoard/config.py) | Config module and root proxy |
| *New* | [`templates/broadcast.html`](file:///c:/Users/Fulfilled/dev/BusBoard/templates/broadcast.html) | WhatsApp announcement & broadcast dashboard |
| `index.html` | [`templates/index.html`](file:///c:/Users/Fulfilled/dev/BusBoard/templates/index.html) | Landing page template |
| *New* | [`templates/message_logs.html`](file:///c:/Users/Fulfilled/dev/BusBoard/templates/message_logs.html) | WhatsApp telemetry and message request log viewer |
| *New* | [`templates/login.html`](file:///c:/Users/Fulfilled/dev/BusBoard/templates/login.html) | Admin session login page |
| `style.css` | [`static/css/style.css`](file:///c:/Users/Fulfilled/dev/BusBoard/static/css/style.css) | Landing page stylesheet |
| `dashboard.css` | [`static/css/dashboard.css`](file:///c:/Users/Fulfilled/dev/BusBoard/static/css/dashboard.css) | Shared admin dashboard stylesheet |
| `main.js` | [`static/js/main.js`](file:///c:/Users/Fulfilled/dev/BusBoard/static/js/main.js) | Landing page JavaScript |
| `setup_routes.py` | [`scripts/setup_routes.py`](file:///c:/Users/Fulfilled/dev/BusBoard/scripts/setup_routes.py) | Route seeder script |
| `generate_docx.py` | [`scripts/generate_docx.py`](file:///c:/Users/Fulfilled/dev/BusBoard/scripts/generate_docx.py) | Pitch deck DOCX generator |
| `generate_pdf.py` | [`scripts/generate_pdf.py`](file:///c:/Users/Fulfilled/dev/BusBoard/scripts/generate_pdf.py) | Pitch deck PDF generator |
| `deck.js` | [`scripts/deck.js`](file:///c:/Users/Fulfilled/dev/BusBoard/scripts/deck.js) | Pitch deck PPTX generator |
| `slides.js` | [`scripts/slides.js`](file:///c:/Users/Fulfilled/dev/BusBoard/scripts/slides.js) | Alternative slide generator |
| `BusBoard_PRD.md` | [`docs/BusBoard_PRD.md`](file:///c:/Users/Fulfilled/dev/BusBoard/docs/BusBoard_PRD.md) | Product Requirements Document |
| `BusBoard_Full_Project_Spec.md` | [`docs/BusBoard_Full_Project_Spec.md`](file:///c:/Users/Fulfilled/dev/BusBoard/docs/BusBoard_Full_Project_Spec.md) | Complete Technical Specification |
| `busboard.db` | *Managed Locally* | Local development SQLite database file |

---

## 📜 Complete Git Commit Log

* `596f2ea` — `fix: resolve IDE template parsing errors by using clean data attributes`
* `37cfe9d` — `chore: add favicon route to clean up browser logs`
* `ac9d92d` — `feat: add WhatsApp broadcast announcement dashboard and API endpoints`
* `049984e` — `fix: add src/busboard/config.py and resilient local SQLite fallback for offline execution and tests`
* `5211324` — `docs: establish Version 1.0.0 baseline and create ROADMAP with prioritized suggestions`
* `5cca00d` — `feat: implement WhatsApp message request log collection dashboard and telemetry`
* `c98ac99` — `fix: resolve dashboard CSS parsing error and improve table responsiveness`
* `f125383` — `feat: add dedicated login page, dashboard navigation tabs, and waitlist entry deletion`
* `6da82d8` — `docs: add CHANGES.md tracking all codebase changes, migrations, and commits`
* `f715bea` — `docs: update README with modular structure, testing guide, and PostgreSQL setup`
* `15c5240` — `test: add automated test suite covering bot commands, ETA math, and Flask endpoints`
* `6631ba5` — `refactor: remove offline SQLite DB support and standardize entirely on PostgreSQL`
* `3588bd5` — `refactor: modularize core backend into src/busboard package with backward-compatible root entrypoints`
* `4450728` — `refactor: extract static assets into static/ and HTML views into templates/`
* `a4f38fa` — `docs: consolidate project specifications into docs directory`
* `96f626c` — `chore: move utility and generation scripts into scripts directory`
* `99f6ba6` — `feat: improve help message with busboard overview and clear database history`
* `0f6304d` — `feat: add first message explanation for new users and track user contacts`
* `fa0e100` — `fix: revert vercel.json to builds format that correctly routes all Flask endpoints`
* `740ee48` — `debug: add /debug-env endpoint to inspect runtime config on Vercel`
* `665cf2b` — `chore: add Python bytecode cache files`
* `cc4ea91` — `fix: restructure Vercel deployment to use serverless rewrites format`
* `89b7753` — `feat: implement 'delete my data' command to actually delete user reports`
* `52d27ec` — `feat: add /delete-data page for Meta app review compliance`
* `2ffe8b4` — `feat: add /privacy policy page for Meta app Live approval`
