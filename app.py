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


@app.route("/debug-env")
@requires_auth
def debug_env():
    import os
    return jsonify({
        "PHONE_NUMBER_ID": config.PHONE_NUMBER_ID,
        "ACCESS_TOKEN_PREFIX": config.ACCESS_TOKEN[:20] + "...",
        "VERIFY_TOKEN": config.VERIFY_TOKEN,
        "DATABASE_URL_SET": bool(config.DATABASE_URL),
        "ENV_PHONE_NUMBER_ID": os.environ.get("PHONE_NUMBER_ID", "NOT_SET"),
    })


@app.route("/privacy")
def privacy():
    return """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>BusBoard — Privacy Policy</title>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; max-width: 760px; margin: 60px auto; padding: 0 24px; color: #1a202c; line-height: 1.7; }
        h1 { font-size: 28px; font-weight: 700; margin-bottom: 4px; }
        h2 { font-size: 18px; font-weight: 600; margin-top: 36px; }
        p, li { font-size: 15px; color: #4a5568; }
        .badge { display: inline-block; background: #011b44; color: #fff; border-radius: 8px; padding: 4px 12px; font-size: 13px; font-weight: 700; margin-bottom: 16px; letter-spacing: 0.5px; }
        .updated { font-size: 13px; color: #718096; margin-bottom: 32px; }
        a { color: #2b6cb0; }
    </style>
</head>
<body>
    <div class="badge">BusBoard</div>
    <h1>Privacy Policy</h1>
    <p class="updated">Last updated: September 2026</p>
    <p>BusBoard is a WhatsApp-based real-time bus tracking service for Lagos BRT commuters. This Privacy Policy explains what information we collect, how we use it, and your rights.</p>
    <h2>1. Information We Collect</h2>
    <p>When you interact with BusBoard via WhatsApp, we collect:</p>
    <ul>
        <li><strong>Phone number</strong> — to identify you and send replies.</li>
        <li><strong>Bus boarding reports</strong> — the stop you boarded from, your destination, and the route.</li>
        <li><strong>Timestamps</strong> — the time your report or query was received.</li>
    </ul>
    <p>We do <strong>not</strong> collect your name, GPS location, payment information, or any other personal data.</p>
    <h2>2. How We Use Your Information</h2>
    <ul>
        <li>To calculate and share real-time bus arrival estimates with other commuters on the same route.</li>
        <li>To display anonymised activity on our admin dashboard (phone numbers are masked, e.g. 2348****78).</li>
    </ul>
    <h2>3. Data Sharing</h2>
    <p>We do not sell, rent, or share your personal data with any third party.</p>
    <h2>4. Data Retention</h2>
    <p>Bus reports are retained for operational purposes and may be deleted upon request.</p>
    <h2>5. Your Rights</h2>
    <p>You may request access to, correction of, or deletion of your data at any time by messaging BusBoard on WhatsApp.</p>
    <h2>6. WhatsApp</h2>
    <p>BusBoard operates through the WhatsApp Business Platform. Your interactions are also subject to <a href="https://www.whatsapp.com/legal/privacy-policy" target="_blank">WhatsApp's Privacy Policy</a>.</p>
    <h2>7. Contact</h2>
    <p>For any questions about this Privacy Policy, please contact us via WhatsApp.</p>
</body>
</html>""", 200


@app.route("/delete-data")
def delete_data():
    return """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>BusBoard — Data Deletion Instructions</title>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; max-width: 760px; margin: 60px auto; padding: 0 24px; color: #1a202c; line-height: 1.7; }
        h1 { font-size: 28px; font-weight: 700; margin-bottom: 4px; }
        h2 { font-size: 18px; font-weight: 600; margin-top: 36px; }
        p, li { font-size: 15px; color: #4a5568; }
        .badge { display: inline-block; background: #011b44; color: #fff; border-radius: 8px; padding: 4px 12px; font-size: 13px; font-weight: 700; margin-bottom: 16px; letter-spacing: 0.5px; }
        .updated { font-size: 13px; color: #718096; margin-bottom: 32px; }
        .step { background: #f7fafc; border-left: 3px solid #011b44; border-radius: 6px; padding: 16px 20px; margin: 16px 0; }
        .step strong { display: block; margin-bottom: 4px; color: #1a202c; }
        code { background: #edf2f7; border-radius: 4px; padding: 2px 6px; font-family: monospace; font-size: 14px; }
        a { color: #2b6cb0; }
    </style>
</head>
<body>
    <div class="badge">BusBoard</div>
    <h1>Data Deletion Instructions</h1>
    <p class="updated">Last updated: September 2026</p>

    <p>BusBoard is committed to protecting your privacy. If you would like to request the deletion of any personal data we hold about you, please follow the steps below.</p>

    <h2>What Data We Store</h2>
    <p>When you interact with BusBoard via WhatsApp, we may store:</p>
    <ul>
        <li>Your WhatsApp phone number</li>
        <li>Bus boarding reports you submitted (stop, destination, route, timestamp)</li>
    </ul>
    <p>We do <strong>not</strong> store your name, photos, GPS location, or any other personal data.</p>

    <h2>How to Request Data Deletion</h2>

    <div class="step">
        <strong>Option 1 — WhatsApp Message (Fastest)</strong>
        Send the word <code>delete my data</code> to the BusBoard WhatsApp number. We will delete all reports associated with your phone number within 48 hours and confirm via WhatsApp.
    </div>

    <div class="step">
        <strong>Option 2 — Manual Request</strong>
        If you are unable to contact us via WhatsApp, you may submit a deletion request by visiting our <a href="/privacy">Privacy Policy</a> page and following the contact instructions there.
    </div>

    <h2>What Happens After Your Request</h2>
    <ul>
        <li>All bus reports linked to your phone number will be permanently deleted from our database.</li>
        <li>Your phone number will be removed from our records.</li>
        <li>Deletion is completed within <strong>48 hours</strong> of a confirmed request.</li>
        <li>You will receive a WhatsApp confirmation once deletion is complete.</li>
    </ul>

    <h2>Questions</h2>
    <p>If you have any questions about data deletion, please contact us via the BusBoard WhatsApp number or refer to our <a href="/privacy">Privacy Policy</a>.</p>
</body>
</html>""", 200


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
    print(f"[DEBUG] Webhook payload: {data}")
    print(f"[DEBUG] Using PHONE_NUMBER_ID: {config.PHONE_NUMBER_ID}")
    print(f"[DEBUG] ACCESS_TOKEN prefix: {config.ACCESS_TOKEN[:20]}...")
    sender, text = parse_message(data)

    if sender and text:
        print(f"[DEBUG] Processing from {sender}: '{text}'")
        reply = process_message(sender, text)
        res = send_message(sender, reply)
        print(f"[DEBUG] Meta API response: {res}")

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


@app.route("/api/dashboard-data")
@requires_auth
def dashboard_data():
    reports = get_all_reports()
    stats = get_stats()

    reports_data = []
    for r in reports:
        sender, from_stop, to_stop, route, travel_minutes, timestamp = r
        masked = sender[:4] + "****" + sender[-2:] if len(sender) >= 6 else "****"
        travel = f"{travel_minutes} mins" if travel_minutes else "—"
        reports_data.append({
            "sender": masked,
            "from_stop": from_stop,
            "to_stop": to_stop,
            "route": route,
            "travel": travel,
            "timestamp": str(timestamp)
        })

    unique_routes = sorted(list(set(r[3] for r in reports)))

    return jsonify({
        "stats": {
            "total_reports": stats['total_reports'],
            "last_hour": stats['last_hour'],
            "unique_users": stats['unique_users'],
            "busiest_route": stats['busiest_route']
        },
        "reports": reports_data,
        "unique_routes": unique_routes
    })


@app.route("/dashboard")
@requires_auth
def dashboard():
    reports = get_all_reports()
    stats = get_stats()

    # Collect unique routes for the filter dropdown
    unique_routes = sorted(set(r[3] for r in reports))

    rows = ""
    for r in reports:
        sender, from_stop, to_stop, route, travel_minutes, timestamp = r
        masked = sender[:4] + "****" + sender[-2:] if len(sender) >= 6 else "****"
        travel = f"{travel_minutes} mins" if travel_minutes else "—"
        rows += f"""
        <tr data-route="{route}">
            <td>{masked}</td>
            <td>{from_stop}</td>
            <td>{to_stop}</td>
            <td><span class="tag">{route}</span></td>
            <td>{travel}</td>
            <td class="muted">{timestamp}</td>
        </tr>
        """

    route_options = '<option value="">All routes</option>'
    for r in unique_routes:
        route_options += f'<option value="{r}">{r}</option>'

    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>BusBoard — Admin Dashboard</title>
        <link rel="stylesheet" href="/dashboard.css">
        <link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><rect width=%22100%22 height=%22100%22 rx=%2225%22 fill=%22%23011b44%22/><text x=%2252%25%22 y=%2252%25%22 dominant-baseline=%22middle%22 text-anchor=%22middle%22 font-family=%22sans-serif%22 font-size=%2250%22 font-weight=%22bold%22 fill=%22%23ffffff%22>BB</text></svg>" type="image/svg+xml">
        <style>
            .filter-bar {{
                display: flex;
                align-items: center;
                gap: 10px;
            }}
            .filter-bar select {{
                background: #0d1b2a;
                color: #e2e8f0;
                border: 1px solid #1e3a5f;
                border-radius: 6px;
                padding: 6px 12px;
                font-size: 13px;
                cursor: pointer;
                outline: none;
            }}
            .filter-bar select:focus {{
                border-color: #3b82f6;
            }}
            .filter-count {{
                font-size: 12px;
                color: #64748b;
            }}
            tr[data-route].hidden {{ display: none; }}
            .sync-pulse {{
                display: inline-block;
                width: 7px;
                height: 7px;
                border-radius: 50%;
                background: #10b981;
                margin-right: 5px;
                box-shadow: 0 0 8px #10b981;
                animation: pulse-ring 2s infinite;
            }}
            @keyframes pulse-ring {{
                0% {{ opacity: 1; transform: scale(1); }}
                50% {{ opacity: 0.4; transform: scale(1.2); }}
                100% {{ opacity: 1; transform: scale(1); }}
            }}
        </style>
    </head>
    <body>
        <header>
            <a class="logo" href="/">
                <span class="badge">BB</span>
                BusBoard
            </a>
            <div class="header-nav">
                <a class="btn" href="/waitlist-dashboard">Waitlist</a>
                <button class="btn" onclick="fetchDashboardData()">↻ Sync</button>
                <span class="live-badge"><span class="dot"></span> Live</span>
            </div>
        </header>

        <main>
            <div class="page-title">Admin Dashboard</div>
            <div class="page-sub">Real-time bus activity across all routes · <span class="sync-pulse"></span><span id="sync-status">Auto-updating live data</span></div>

            <div class="stats-grid">
                <div class="stat-card">
                    <div class="stat-label">Total Reports</div>
                    <div class="stat-value" id="stat-total">{stats['total_reports']}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Last Hour</div>
                    <div class="stat-value accent" id="stat-last-hour">{stats['last_hour']}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Unique Users</div>
                    <div class="stat-value" id="stat-unique">{stats['unique_users']}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Busiest Route</div>
                    <div class="stat-value" id="stat-busiest" style="font-size:20px;letter-spacing:-0.5px">{stats['busiest_route']}</div>
                </div>
            </div>

            <div class="card">
                <div class="card-header">
                    <span class="card-title">Recent Reports</span>
                    <div class="filter-bar">
                        <select id="route-filter" aria-label="Filter by route" onchange="applyFilter()">
                            {route_options}
                        </select>
                        <span class="filter-count" id="filter-count"></span>
                    </div>
                </div>
                <table id="reports-table">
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
                    <tbody id="reports-body">
                        {'<tr><td colspan="6" class="empty">No reports yet</td></tr>' if not reports else rows}
                    </tbody>
                </table>
            </div>
        </main>

        <script>
            const STORAGE_KEY = 'busboard_route_filter';

            function applyFilter() {{
                const select = document.getElementById('route-filter');
                const chosen = select ? select.value : '';
                if (select) localStorage.setItem(STORAGE_KEY, chosen);

                const rows = document.querySelectorAll('#reports-body tr[data-route]');
                let visible = 0;
                rows.forEach(row => {{
                    const match = !chosen || row.dataset.route === chosen;
                    row.classList.toggle('hidden', !match);
                    if (match) visible++;
                }});

                const counter = document.getElementById('filter-count');
                if (counter) {{
                    counter.textContent = chosen ? `${{visible}} row${{visible !== 1 ? 's' : ''}}` : '';
                }}
            }}

            // Restore filter from localStorage on load
            (function () {{
                const saved = localStorage.getItem(STORAGE_KEY) || '';
                const select = document.getElementById('route-filter');
                if (select) {{
                    select.value = saved;
                    applyFilter();
                }}
            }})();

            // Background AJAX polling function (updates stats & table without full page refresh)
            async function fetchDashboardData() {{
                try {{
                    const res = await fetch('/api/dashboard-data', {{ headers: {{ 'Accept': 'application/json' }} }});
                    if (!res.ok) return;
                    const data = await res.json();

                    // Update stat cards dynamically
                    document.getElementById('stat-total').textContent = data.stats.total_reports;
                    document.getElementById('stat-last-hour').textContent = data.stats.last_hour;
                    document.getElementById('stat-unique').textContent = data.stats.unique_users;
                    document.getElementById('stat-busiest').textContent = data.stats.busiest_route;

                    // Update filter dropdown options if routes changed
                    const select = document.getElementById('route-filter');
                    const currentSelection = select ? select.value : '';
                    let routeOptionsHtml = '<option value="">All routes</option>';
                    data.unique_routes.forEach(r => {{
                        routeOptionsHtml += `<option value="${{r}}">${{r}}</option>`;
                    }});
                    if (select && select.innerHTML !== routeOptionsHtml) {{
                        select.innerHTML = routeOptionsHtml;
                        select.value = currentSelection;
                    }}

                    // Rebuild table rows seamlessly
                    const body = document.getElementById('reports-body');
                    if (data.reports.length === 0) {{
                        body.innerHTML = '<tr><td colspan="6" class="empty">No reports yet</td></tr>';
                    }} else {{
                        let rowsHtml = '';
                        data.reports.forEach(r => {{
                            rowsHtml += `
                            <tr data-route="${{r.route}}">
                                <td>${{r.sender}}</td>
                                <td>${{r.from_stop}}</td>
                                <td>${{r.to_stop}}</td>
                                <td><span class="tag">${{r.route}}</span></td>
                                <td>${{r.travel}}</td>
                                <td class="muted">${{r.timestamp}}</td>
                            </tr>
                            `;
                        }});
                        body.innerHTML = rowsHtml;
                    }}

                    // Re-apply filter preference to newly rendered rows
                    applyFilter();

                    // Update last sync time indicator
                    const now = new Date();
                    const timeStr = now.toLocaleTimeString();
                    const statusEl = document.getElementById('sync-status');
                    if (statusEl) statusEl.textContent = `Auto-updated ${{timeStr}}`;

                }} catch (err) {{
                    console.warn('Dashboard live sync error:', err);
                }}
            }}

            // Poll for live updates every 5 seconds (smooth background update without page reload)
            setInterval(fetchDashboardData, 5000);
        </script>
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