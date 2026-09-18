# BusBoard — Change Log & Architecture History

This document tracks all changes, refactorings, structural evolutions, and architectural decisions in the BusBoard repository.

---

## [Version 1.0.0] — September 2026 (Baseline Established)

The repository has reached **Version 1.0.0**. For future suggestions, feature enhancements, and technical specifications organized in recommended priority order, see [`ROADMAP.md`](file:///home/th3mw/DEV/BusBoard/ROADMAP.md).

---

## [Current] — September 2026

### Milestone: WhatsApp Message Request Log Collection Dashboard
- **Database Schema Migration (`message_logs`)**:
  - Added `message_logs` table with fields `id`, `sender`, `message_text`, `intent`, `reply_text`, `status`, `meta_message_id`, `raw_payload`, and `created_at`.
  - Added performance indexes on `created_at DESC`, `sender`, and `intent`.
  - Implemented data access queries in [`src/busboard/database.py`](file:///home/th3mw/DEV/BusBoard/src/busboard/database.py): `log_message_request`, `get_message_logs`, `get_message_logs_stats`, `delete_message_log`, and `get_all_message_logs_csv`.
- **Intent Classification & Webhook Instrumentation**:
  - Implemented `classify_intent()` in [`src/busboard/bot.py`](file:///home/th3mw/DEV/BusBoard/src/busboard/bot.py) categorizing requests into `boarded`, `eta_query`, `fare`, `routes`, `help`, `delete_data`, and `unrecognized`.
  - Instrumented `POST /webhook` in [`src/busboard/__init__.py`](file:///home/th3mw/DEV/BusBoard/src/busboard/__init__.py) to capture every inbound commuter request, intent, bot reply, Meta delivery response, and raw JSON payload defensively without blocking webhook handshakes.
- **Dedicated Admin Dashboard (`/messages` & `/message-logs`)**:
  - Created [`templates/message_logs.html`](file:///home/th3mw/DEV/BusBoard/templates/message_logs.html) with real-time stat cards (Total Messages, Last Hour, Unique Senders, Top Intent).
  - Added real-time search by phone number or keyword, and filter by intent category.
  - Added interactive raw Webhook JSON modal inspector (`{ } JSON`).
  - Added asynchronous entry deletion (`POST /messages/delete/<id>`) and CSV export (`GET /messages/export`).
  - Integrated 6-second live polling (`GET /api/message-logs`) for real-time log collection.
  - Added `WhatsApp Logs` navigation tab to [`templates/dashboard.html`](file:///home/th3mw/DEV/BusBoard/templates/dashboard.html) and [`templates/waitlist_dashboard.html`](file:///home/th3mw/DEV/BusBoard/templates/waitlist_dashboard.html).
- **Test Suite Expansion**:
  - Added 5 integration tests in [`tests/test_app.py`](file:///home/th3mw/DEV/BusBoard/tests/test_app.py) covering message log dashboard, API, webhook logging, deletion, and CSV export.

---

### Milestone: Dashboard Enhancements, Dedicated Login Page & Waitlist Deletion
- **Dedicated `/login` Page**:
  - Implemented [`templates/login.html`](file:///home/th3mw/DEV/BusBoard/templates/login.html) styled with BusBoard's design palette (`--blue-900`, `Space Grotesk`, `BB` brand badge).
  - Replaced browser HTTP Basic Auth popups for browser visitors with session-based authentication.
  - Added secure redirect handling (`next` parameter) preventing open redirect exploits.
  - Added `/logout` route clearing the session and returning to `/login`.
  - Preserved HTTP Basic Auth header support for external API clients, curl, and automated tests.
- **Unified Dashboard Navigation**:
  - Added active tab indicators in headers for **Live Reports** (`/dashboard`) vs **Waitlist Signups** (`/waitlist-dashboard`).
  - Added quick links to the landing page and a prominent **Sign Out** button.
  - Added an **Admin Dashboard** link in the landing page footer.
- **Waitlist Entry Deletion**:
  - Updated [`src/busboard/database.py`](file:///home/th3mw/DEV/BusBoard/src/busboard/database.py) to return `id` in `get_waitlist_entries()`.
  - Added `delete_waitlist_entry(entry_id)` query executing `DELETE FROM waitlist WHERE id = %s`.
  - Created authenticated endpoint `POST /waitlist/delete/<int:entry_id>`.
  - Added interactive "Delete" buttons in [`templates/waitlist_dashboard.html`](file:///home/th3mw/DEV/BusBoard/templates/waitlist_dashboard.html) with confirmation dialog and dynamic row removal.
- **Dashboard & Signups CSS Fix & UI Refinements**:
  - Resolved CSS parsing bug in [`static/css/dashboard.css`](file:///home/th3mw/DEV/BusBoard/static/css/dashboard.css) caused by an unclosed `.btn:hover` block that suppressed table, card, tag, and grid styles.
  - Added responsive `.table-responsive` containers preventing desktop clipping and enabling smooth touch scrolling on mobile devices.
  - Standardized `.filter-bar` and select styling inside `dashboard.css` using the BusBoard color palette.
  - Added `.btn-logout` styling for the sign out button.
  - Formatted and truncated timestamp microsecond fractions cleanly on both dashboards.
  - Visual verification executed and confirmed via headless Playwright browser.
- **Test Suite Expansion**:
  - Expanded test suite from 27 to 33 tests in [`tests/test_app.py`](file:///home/th3mw/DEV/BusBoard/tests/test_app.py) verifying login, logout, unauthenticated redirects, session access, and waitlist deletion.

---

## Milestone: Codebase Modularization & PostgreSQL Standardization

A major refactoring was executed to clean up scattered root files, establish a standard Python/Flask directory structure, extract inline HTML views into Jinja2 templates, eliminate the offline SQLite database in favor of pure PostgreSQL (Neon DB), and introduce a comprehensive automated test suite.

---

### Detailed Changes

#### 1. Directory Structure & Modularization
- **Created `src/busboard/` Application Package**:
  - [`src/busboard/__init__.py`](file:///home/th3mw/DEV/BusBoard/src/busboard/__init__.py): Application factory pattern (`create_app()`) registering all webhooks, landing page, waitlist API, compliance pages, and HTTP Basic Auth admin dashboards.
  - [`src/busboard/bot.py`](file:///home/th3mw/DEV/BusBoard/src/busboard/bot.py): WhatsApp conversational parser, intent handlers, fare estimation, peak-hour calculations, and OpenRouteService (ORS) API integrations.
  - [`src/busboard/database.py`](file:///home/th3mw/DEV/BusBoard/src/busboard/database.py): Pure PostgreSQL database persistence layer.
  - [`src/busboard/config.py`](file:///home/th3mw/DEV/BusBoard/src/busboard/config.py): Centralized environment variable loader.
- **Root Entrypoint Proxies**:
  - Maintained root [`app.py`](file:///home/th3mw/DEV/BusBoard/app.py) exporting `app = create_app()`, ensuring zero disruption for Gunicorn (`Procfile`), Vercel (`vercel.json` and `api/index.py`), and local execution (`python app.py`).
  - Maintained root [`config.py`](file:///home/th3mw/DEV/BusBoard/config.py), [`database.py`](file:///home/th3mw/DEV/BusBoard/database.py), and [`bot.py`](file:///home/th3mw/DEV/BusBoard/bot.py) proxies to satisfy PRD Section 11 constraint #5 and retain backward compatibility for direct imports.

#### 2. Templates & Frontend View Extraction
- Extracted over 400 lines of raw inline HTML strings in `app.py` into dedicated Jinja2 template files:
  - [`templates/index.html`](file:///home/th3mw/DEV/BusBoard/templates/index.html): Landing page with live arrival board animation and waitlist form.
  - [`templates/dashboard.html`](file:///home/th3mw/DEV/BusBoard/templates/dashboard.html): Real-time admin tracker with auto-refresh AJAX polling and route filter dropdown.
  - [`templates/waitlist_dashboard.html`](file:///home/th3mw/DEV/BusBoard/templates/waitlist_dashboard.html): Waitlist registrations dashboard with CSV export link.
  - [`templates/privacy.html`](file:///home/th3mw/DEV/BusBoard/templates/privacy.html): Meta app review compliant privacy policy.
  - [`templates/delete_data.html`](file:///home/th3mw/DEV/BusBoard/templates/delete_data.html): Meta app review compliant user data deletion instructions.

#### 3. Static Assets Reorganization & Route Aliases
- Moved static files from repository root into organized subdirectories:
  - `style.css` ➔ [`static/css/style.css`](file:///home/th3mw/DEV/BusBoard/static/css/style.css)
  - `dashboard.css` ➔ [`static/css/dashboard.css`](file:///home/th3mw/DEV/BusBoard/static/css/dashboard.css)
  - `main.js` ➔ [`static/js/main.js`](file:///home/th3mw/DEV/BusBoard/static/js/main.js)
- Registered backward-compatible route aliases in Flask (`/style.css`, `/main.js`, `/dashboard.css`) so legacy references, external bookmarks, and browser caches never break.

#### 4. Complete SQLite Removal & PostgreSQL (Neon DB) Standardization
- **Deleted `busboard.db`**: Removed the offline SQLite database file from repository root.
- **Removed `sqlite3`**: Removed `import sqlite3` and all SQLite-specific branching across `database.py`, `bot.py`, and `scripts/setup_routes.py`.
- **Pure PostgreSQL Implementation**:
  - Replaced parameter translation logic with native PostgreSQL `%s` placeholders.
  - Standardized schema DDL using `SERIAL PRIMARY KEY`, `VARCHAR`, `TIMESTAMP`, and `ON CONFLICT (sender) DO NOTHING`.
  - Configured connection handling for Neon DB connection strings, automatically stripping unsupported query parameters (e.g. `channel_binding`).
- **Updated Configuration**:
  - Updated [`.env.example`](file:///home/th3mw/DEV/BusBoard/.env.example) to require `DATABASE_URL` for PostgreSQL/Neon DB.

#### 5. Scripts and Documentation Organization
- **Normalized `scripts/` Directory**:
  - Consolidated [`setup_routes.py`](file:///home/th3mw/DEV/BusBoard/scripts/setup_routes.py), [`generate_docx.py`](file:///home/th3mw/DEV/BusBoard/scripts/generate_docx.py), [`generate_pdf.py`](file:///home/th3mw/DEV/BusBoard/scripts/generate_pdf.py), [`deck.js`](file:///home/th3mw/DEV/BusBoard/scripts/deck.js), and [`slides.js`](file:///home/th3mw/DEV/BusBoard/scripts/slides.js) into lowercase `scripts/`.
  - Added project root resolution to `sys.path` across Python scripts so they can be run directly from any directory.
  - Removed hardcoded Windows user paths from `generate_docx.py`.
  - Added `deck` and `slides` convenience scripts to [`package.json`](file:///home/th3mw/DEV/BusBoard/package.json).
- **Consolidated `docs/`**:
  - Moved [`BusBoard_PRD.md`](file:///home/th3mw/DEV/BusBoard/docs/BusBoard_PRD.md) and [`BusBoard_Full_Project_Spec.md`](file:///home/th3mw/DEV/BusBoard/docs/BusBoard_Full_Project_Spec.md) into `docs/` alongside the generated PDF/DOCX decks.

#### 6. Automated Testing Suite (`tests/`)
- Created full test suite:
  - [`tests/__init__.py`](file:///home/th3mw/DEV/BusBoard/tests/__init__.py)
  - [`tests/test_bot.py`](file:///home/th3mw/DEV/BusBoard/tests/test_bot.py): Unit tests for payload parsing, route resolution, fuzzy stop suggestions, fare calculations, peak-hour windows, onboarding flows, and user deletion.
  - [`tests/test_app.py`](file:///home/th3mw/DEV/BusBoard/tests/test_app.py): Integration tests for landing page rendering, static asset delivery, Meta verification handshake (`GET /webhook`), message dispatch (`POST /webhook`), waitlist API (`POST /waitlist`), and HTTP Basic Auth protected dashboards.
- **Verification**: All 27 tests pass with exit code 0.

#### 7. Bug Fixes & Resiliency
- **Case-Insensitive Stop Name Resolution**: Fixed an issue where stop names like `"CMS"` failed route resolution when commuters input lowercase `"cms"` (which `.title()` converted to `"Cms"`). Updated stop queries in `database.py` to use `LOWER(stop_name) = LOWER(%s)`.
- **Footer Compliance Links**: Added direct links to `/privacy` and `/delete-data` in the landing page footer.

---

### File Movement & Mapping Table

| Original Path | New Path | Description |
| :--- | :--- | :--- |
| `app.py` | [`src/busboard/__init__.py`](file:///home/th3mw/DEV/BusBoard/src/busboard/__init__.py) + [`app.py`](file:///home/th3mw/DEV/BusBoard/app.py) | Application factory and root proxy entrypoint |
| `bot.py` | [`src/busboard/bot.py`](file:///home/th3mw/DEV/BusBoard/src/busboard/bot.py) + [`bot.py`](file:///home/th3mw/DEV/BusBoard/bot.py) | Conversational engine and root proxy |
| `database.py` | [`src/busboard/database.py`](file:///home/th3mw/DEV/BusBoard/src/busboard/database.py) + [`database.py`](file:///home/th3mw/DEV/BusBoard/database.py) | PostgreSQL persistence and root proxy |
| `config.py` | [`src/busboard/config.py`](file:///home/th3mw/DEV/BusBoard/src/busboard/config.py) + [`config.py`](file:///home/th3mw/DEV/BusBoard/config.py) | Config module and root proxy |
| `index.html` | [`templates/index.html`](file:///home/th3mw/DEV/BusBoard/templates/index.html) | Landing page template |
| `style.css` | [`static/css/style.css`](file:///home/th3mw/DEV/BusBoard/static/css/style.css) | Landing page stylesheet |
| `dashboard.css` | [`static/css/dashboard.css`](file:///home/th3mw/DEV/BusBoard/static/css/dashboard.css) | Dashboard stylesheet |
| `main.js` | [`static/js/main.js`](file:///home/th3mw/DEV/BusBoard/static/js/main.js) | Landing page JavaScript |
| `setup_routes.py` | [`scripts/setup_routes.py`](file:///home/th3mw/DEV/BusBoard/scripts/setup_routes.py) | Route seeder script |
| `generate_docx.py` | [`scripts/generate_docx.py`](file:///home/th3mw/DEV/BusBoard/scripts/generate_docx.py) | Pitch deck DOCX generator |
| `generate_pdf.py` | [`scripts/generate_pdf.py`](file:///home/th3mw/DEV/BusBoard/scripts/generate_pdf.py) | Pitch deck PDF generator |
| `deck.js` | [`scripts/deck.js`](file:///home/th3mw/DEV/BusBoard/scripts/deck.js) | Pitch deck PPTX generator |
| `slides.js` | [`scripts/slides.js`](file:///home/th3mw/DEV/BusBoard/scripts/slides.js) | Alternative slide generator |
| `BusBoard_PRD.md` | [`docs/BusBoard_PRD.md`](file:///home/th3mw/DEV/BusBoard/docs/BusBoard_PRD.md) | Product Requirements Document |
| `BusBoard_Full_Project_Spec.md` | [`docs/BusBoard_Full_Project_Spec.md`](file:///home/th3mw/DEV/BusBoard/docs/BusBoard_Full_Project_Spec.md) | Complete Technical Specification |
| `busboard.db` | *Deleted* | Removed offline SQLite database |

---

### Recent Git Commits

- `f715bea` — `docs: update README with modular structure, testing guide, and PostgreSQL setup`
- `15c5240` — `test: add automated test suite covering bot commands, ETA math, and Flask endpoints`
- `6631ba5` — `refactor: remove offline SQLite DB support and standardize entirely on PostgreSQL`
- `3588bd5` — `refactor: modularize core backend into src/busboard package with backward-compatible root entrypoints`
- `4450728` — `refactor: extract static assets into static/ and HTML views into templates/`
- `a4f38fa` — `docs: consolidate project specifications into docs directory`
- `96f626c` — `chore: move utility and generation scripts into scripts directory`
- `99f6ba6` — `feat: improve help message with busboard overview and clear database history`
- `0f6304d` — `feat: add first message explanation for new users and track user contacts`
- `fa0e100` — `fix: revert vercel.json to builds format that correctly routes all Flask endpoints`
