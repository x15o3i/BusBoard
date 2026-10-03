# BusBoard

**BusBoard** is a crowdsourced, WhatsApp-based bus arrival estimation and fare inquiry platform tailored for Lagos BRT (Bus Rapid Transit) commuters.

By turning passengers on buses into live sensors, commuters can report when they board a bus, and waiting riders receive calculated arrival times (ETAs) and fares directly in WhatsApp — with zero app installation, zero account setup, and zero GPS hardware on buses.

---

## Key Features

- **WhatsApp Conversational Bot**:
  - `boarded [stop] [destination]`: Log a bus boarding, look up next stop ETA, and update crowdsourced positions.
  - `[stop] [destination]`: Query live arrival times (shows closest and second-closest buses en route).
  - `fare [stop] [destination]`: Instant naira fare estimation based on stop distance.
  - `routes`: Formatted listing of all active routes and corridor stops.
  - `help` / `hi`: Interactive onboarding guide and command reference.
  - `delete my data`: Self-service user data and report deletion for Meta privacy compliance.
- **Real-Time Routing**: Integrates with the **OpenRouteService (ORS) API** for driving travel times between corridor stops.
- **Lagos Peak-Hour Intelligence**: Detects Lagos West Africa Time (WAT) weekday rush hours (06:30–09:00 & 16:30–19:30) and automatically appends delay warnings to ETAs.
- **15-Minute Data Freshness Window**: Strictly excludes reports older than 15 minutes to guarantee accuracy.
- **Modern Landing Page**: Responsive landing page with animated departure reels, FAQ accordions, and waitlist registration.
- **Admin Dashboards & Operational Endpoints**:
  - `/dashboard`: Real-time view of all bus reports across routes with dynamic 5-second polling and client-side route filtering.
  - `/waitlist-dashboard`: Admin view of early access signups with CSV export and row deletion.
  - `/messages`: WhatsApp message request logs, intent tagging, and raw payload inspection.
  - `/broadcast`: Admin WhatsApp broadcast announcement tool with live mobile preview and audience segmentation.
  - `/healthz`: Unauthenticated JSON healthcheck and telemetry endpoint reporting live database latency, pool stats, and third-party API configurations.
- **Security & Rate Limiting**: Brute-force protection on `/login` (5 attempts/min) and `/waitlist` (10 submissions/hr) via `Flask-Limiter` with explicit `@limiter.exempt` for Meta WhatsApp webhooks.
- **Cloud Database & Connection Pooling**: Powered by **PostgreSQL (Neon DB)** with `ThreadedConnectionPool` (2–10 warm connections), safe context managers (`get_db_cursor`), and transparent local SQLite development fallback.

---

## Tech Stack

- **Backend**: Python 3.10+, Flask
- **Database**: PostgreSQL (Neon DB) via `psycopg2-binary`
- **Frontend**: Vanilla HTML5, CSS3 (variables, grid/flexbox), Vanilla JavaScript (Intersection Observer, asynchronous polling)
- **External APIs**: Meta WhatsApp Cloud API (Graph API v18.0), OpenRouteService Driving Directions API
- **Package Managers**: `uv` (Python), `bun` / `pnpm` (Node tooling)

---

## Project Structure

```text
BusBoard/
├── api/
│   └── index.py               # Vercel serverless entrypoint
├── docs/                      # Architecture, PRD, and pitch specifications
│   ├── BusBoard_PRD.md
│   ├── BusBoard_Full_Project_Spec.md
│   └── ...
├── scripts/                   # Route seeding, pitch deck, and PDF utility scripts
│   ├── setup_routes.py        # Seed route durations via ORS
│   ├── generate_docx.py       # Pitch deck DOCX generator
│   ├── generate_pdf.py        # PDF documentation generator
│   ├── deck.js                # PPTX presentation generator
│   └── slides.js              # Slide generator
├── src/
│   └── busboard/              # Core application package
│       ├── __init__.py        # App factory & route definitions
│       ├── bot.py             # WhatsApp conversational engine & ORS client
│       ├── database.py        # PostgreSQL (Neon DB) persistence layer
│       └── config.py          # Configuration loader & defaults
├── static/                    # Frontend static assets
│   ├── css/
│   │   ├── style.css          # Landing page styles
│   │   └── dashboard.css      # Shared dashboard styles
│   └── js/
│       └── main.js            # Landing page interactivity
├── templates/                 # Modular Jinja2 HTML templates
│   ├── index.html             # Landing page
│   ├── login.html             # Dedicated admin login page
│   ├── dashboard.html         # Live bus tracking admin dashboard
│   ├── waitlist_dashboard.html# Waitlist admin dashboard
│   ├── message_logs.html      # WhatsApp message requests log dashboard
│   ├── privacy.html           # Meta privacy policy
│   └── delete_data.html       # Meta data deletion instructions
├── tests/                     # Automated test suite
│   ├── __init__.py
│   ├── test_bot.py            # Unit tests for bot parsing, routing & math
│   └── test_app.py            # Integration tests for Flask endpoints & auth
├── .env.example
├── .gitignore
├── app.py                     # Root application entrypoint (Gunicorn / Vercel / dev)
├── CHANGES.md                 # Change log and architecture history
├── ROADMAP.md                 # Strategic product roadmap & V1 suggestions
├── config.py                  # Root proxy to src.busboard.config
├── package.json               # Node dependencies & deck scripts
├── Procfile                   # Gunicorn Procfile (web: gunicorn app:app)
├── requirements.txt           # Python dependencies
└── vercel.json                # Vercel serverless configuration
```

---

## Setup Instructions

### 1. Prerequisites
- Python 3.10+ (recommended: [`uv`](https://github.com/astral-sh/uv))
- PostgreSQL database (e.g. [Neon DB](https://neon.tech/))
- Meta WhatsApp Business Cloud API credentials
- OpenRouteService API key

### 2. Installation
Clone the repository and install dependencies with `uv`:
```bash
git clone https://github.com/x15o3i/BusBoard.git
cd BusBoard

# Install Python dependencies using uv
uv pip install -r requirements.txt
```

### 3. Configuration
Copy `.env.example` to `.env` and fill in your credentials:
```bash
cp .env.example .env
```

```ini
# PostgreSQL (Neon DB) URL
DATABASE_URL=postgresql://user:password@ep-xyz.region.aws.neon.tech/busboard?sslmode=require

# WhatsApp Cloud API credentials
ACCESS_TOKEN=your_whatsapp_access_token
PHONE_NUMBER_ID=your_phone_number_id
VERIFY_TOKEN=busboard_verify_token

# OpenRouteService API Key
ORS_API_KEY=your_ors_api_key

# Admin Dashboard Auth
ADMIN_USERNAME=admin
ADMIN_PASSWORD=your_secure_password
```

### 4. Database Setup & Seeding
The database schema (`routes`, `reports`, `waitlist`, `users`) is automatically verified and initialized on startup.

To recalculate and seed live travel times from OpenRouteService for all Lagos corridors:
```bash
uv run python scripts/setup_routes.py
```

### 5. Running the Application

Start the Flask application:
```bash
uv run python app.py
```
The server will start on `http://127.0.0.1:5000`.

To run with Gunicorn in production:
```bash
uv run gunicorn app:app
```

---

## Running the Automated Test Suite

BusBoard includes a comprehensive automated test suite in `tests/` covering bot message parsing, ETA position extrapolation, fare calculations, peak hour detection, webhook handshakes, and authenticated dashboards:

```bash
uv run python -m unittest discover -s tests -p "test_*.py" -v
```

---

## Webhook & Tunneling (Local Development)

Expose your local development server to WhatsApp using ngrok:
```bash
ngrok http 5000
```
Configure your webhook URL in the Meta App Dashboard:
`https://<your-ngrok-subdomain>.ngrok-free.dev/webhook`
Set the Verify Token to match `VERIFY_TOKEN` in your `.env`.

---

## Admin Dashboards & Authentication

BusBoard provides password-protected administrative interfaces:
- **Login**: `http://127.0.0.1:5000/login` — Session-based authentication portal using credentials defined in `.env` (`ADMIN_USERNAME` / `ADMIN_PASSWORD`).
- **Live Reports Tracker**: `http://127.0.0.1:5000/dashboard` — Real-time bus crowd and movement monitor with auto-refreshing AJAX polling.
- **Waitlist Management**: `http://127.0.0.1:5000/waitlist-dashboard` — Commuter signup records, CSV export, and entry deletion capabilities.
- **WhatsApp Message Request Logs**: `http://127.0.0.1:5000/messages` — Real-time telemetry log collection capturing incoming commuter requests, classified intents, bot responses, Meta delivery statuses, raw webhook JSON payloads, and CSV exports.
- **Logout**: `http://127.0.0.1:5000/logout` — Destroys active admin session.

> **Note**: Both session-based browser logins and HTTP Basic Auth headers (for automated scripts/tests) are fully supported.

---

## Meta App Review & Compliance Pages

- **Privacy Policy**: `http://127.0.0.1:5000/privacy`
- **Data Deletion Instructions**: `http://127.0.0.1:5000/delete-data`
- **In-Chat Data Deletion**: Commuters can send `delete my data` to permanently purge their reports and user records.

---

## Presentation & Pitch Deck Generation

Generate the investor pitch presentation using Node.js:
```bash
bun run deck     # Generates PPTX pitch deck
bun run slides   # Generates alternative slide variations
```

---

## License

Copyright 2026 BusBoard. Built in Lagos, Built for Lagos.
