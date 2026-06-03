"""Flask webhook server for WhatsApp BusBoard bot."""

from flask import Flask, request, jsonify, send_from_directory
import os
import config
from bot import parse_message, process_message, send_message
from database import init_db, seed_routes, add_waitlist_entry, get_waitlist_entries

app = Flask(__name__)
init_db()
seed_routes()


@app.route("/")
def landing_page():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    return send_from_directory(base_dir, "index.html")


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

from database import init_db, seed_routes, get_all_reports, get_stats

@app.route("/dashboard")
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
        <title>BusBoard Admin</title>
        <link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&family=Geist+Mono:wght@400;500&display=swap" rel="stylesheet">
        <style>
            *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

            body {{
                background: #f5f5f4;
                color: #1a1a1a;
                font-family: 'Geist', sans-serif;
                font-size: 14px;
                min-height: 100vh;
            }}

            header {{
                background: #fff;
                border-bottom: 1px solid #e5e5e5;
                padding: 0 32px;
                height: 56px;
                display: flex;
                align-items: center;
                justify-content: space-between;
            }}

            .logo {{
                font-size: 16px;
                font-weight: 700;
                letter-spacing: -0.4px;
                color: #1a1a1a;
            }}

            .logo span {{ color: #e85d04; }}

            .live {{
                display: flex;
                align-items: center;
                gap: 6px;
                font-size: 12px;
                color: #666;
                font-family: 'Geist Mono', monospace;
            }}

            .dot {{
                width: 7px;
                height: 7px;
                background: #22c55e;
                border-radius: 50%;
                animation: blink 1.5s infinite;
            }}

            @keyframes blink {{
                0%, 100% {{ opacity: 1; }}
                50% {{ opacity: 0.3; }}
            }}

            main {{
                max-width: 1100px;
                margin: 0 auto;
                padding: 32px 24px;
            }}

            .page-title {{
                font-size: 22px;
                font-weight: 700;
                letter-spacing: -0.5px;
                margin-bottom: 4px;
            }}

            .page-sub {{
                font-size: 13px;
                color: #888;
                margin-bottom: 28px;
            }}

            .stats-grid {{
                display: grid;
                grid-template-columns: repeat(4, 1fr);
                gap: 14px;
                margin-bottom: 28px;
            }}

            .stat-card {{
                background: #fff;
                border: 1px solid #e5e5e5;
                border-radius: 10px;
                padding: 20px 22px;
            }}

            .stat-label {{
                font-size: 12px;
                color: #888;
                margin-bottom: 10px;
                font-weight: 500;
            }}

            .stat-value {{
                font-size: 32px;
                font-weight: 700;
                letter-spacing: -1px;
                color: #1a1a1a;
                line-height: 1;
            }}

            .stat-value.accent {{ color: #e85d04; }}

            .card {{
                background: #fff;
                border: 1px solid #e5e5e5;
                border-radius: 10px;
                overflow: hidden;
            }}

            .card-header {{
                padding: 16px 22px;
                border-bottom: 1px solid #e5e5e5;
                display: flex;
                align-items: center;
                justify-content: space-between;
            }}

            .card-title {{
                font-size: 14px;
                font-weight: 600;
                color: #1a1a1a;
            }}

            .refresh {{
                font-size: 12px;
                color: #888;
                text-decoration: none;
                font-family: 'Geist Mono', monospace;
                padding: 5px 12px;
                border: 1px solid #e5e5e5;
                border-radius: 6px;
                transition: all 0.15s;
            }}

            .refresh:hover {{
                background: #f5f5f4;
                color: #1a1a1a;
            }}

            table {{
                width: 100%;
                border-collapse: collapse;
            }}

            thead th {{
                font-size: 11px;
                font-weight: 600;
                color: #888;
                text-transform: uppercase;
                letter-spacing: 0.8px;
                padding: 10px 22px;
                text-align: left;
                background: #fafafa;
                border-bottom: 1px solid #e5e5e5;
            }}

            tbody tr {{
                border-bottom: 1px solid #f0f0f0;
                transition: background 0.1s;
            }}

            tbody tr:last-child {{ border-bottom: none; }}
            tbody tr:hover {{ background: #fafafa; }}

            tbody td {{
                padding: 13px 22px;
                font-size: 13px;
                color: #1a1a1a;
                font-family: 'Geist Mono', monospace;
            }}

            .tag {{
                background: #fff4ee;
                color: #e85d04;
                border: 1px solid #fcd9c4;
                padding: 2px 9px;
                border-radius: 4px;
                font-size: 11px;
                font-weight: 600;
                letter-spacing: 0.5px;
            }}

            .muted {{
                color: #aaa !important;
                font-size: 12px !important;
            }}

            .empty {{
                text-align: center;
                padding: 48px;
                color: #aaa;
                font-family: 'Geist', sans-serif;
            }}

            @media (max-width: 768px) {{
                .stats-grid {{ grid-template-columns: repeat(2, 1fr); }}
                main {{ padding: 20px 16px; }}
            }}
        </style>
        <script defer src="https://cdn.vercel-insights.com/v1/script.js"></script>
    </head>
    <body>
        <header>
            <div class="logo">Bus<span>Board</span></div>
            <div class="live"><div class="dot"></div> Live</div>
        </header>

        <main>
            <div class="page-title">Admin Dashboard</div>
            <div class="page-sub">Real-time bus activity across all routes</div>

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
                    <a href="/dashboard" class="refresh">↻ Refresh</a>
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

        <script>
            setTimeout(() => location.reload(), 30000);
        </script>
    </body>
    </html>
    """
    return html


@app.route("/waitlist-dashboard")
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
    <html lang=\"en\">
    <head>
        <meta charset=\"UTF-8\">
        <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">
        <title>BusBoard Waitlist</title>
        <link href=\"https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&family=Geist+Mono:wght@400;500&display=swap\" rel=\"stylesheet\">
        <style>
            *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

            body {{
                background: #f5f5f4;
                color: #1a1a1a;
                font-family: 'Geist', sans-serif;
                font-size: 14px;
                min-height: 100vh;
            }}

            header {{
                background: #fff;
                border-bottom: 1px solid #e5e5e5;
                padding: 0 32px;
                height: 56px;
                display: flex;
                align-items: center;
                justify-content: space-between;
            }}

            .logo {{
                font-size: 16px;
                font-weight: 700;
                letter-spacing: -0.4px;
                color: #1a1a1a;
            }}

            .logo span {{ color: #e85d04; }}

            main {{
                max-width: 1100px;
                margin: 0 auto;
                padding: 32px 24px;
            }}

            .page-title {{
                font-size: 22px;
                font-weight: 700;
                letter-spacing: -0.5px;
                margin-bottom: 4px;
            }}

            .page-sub {{
                font-size: 13px;
                color: #888;
                margin-bottom: 24px;
            }}

            .card {{
                background: #fff;
                border: 1px solid #e5e5e5;
                border-radius: 10px;
                overflow: hidden;
            }}

            .card-header {{
                padding: 16px 22px;
                border-bottom: 1px solid #e5e5e5;
                display: flex;
                align-items: center;
                justify-content: space-between;
            }}

            .card-title {{
                font-size: 14px;
                font-weight: 600;
                color: #1a1a1a;
            }}

            .refresh {{
                font-size: 12px;
                color: #888;
                text-decoration: none;
                font-family: 'Geist Mono', monospace;
                padding: 5px 12px;
                border: 1px solid #e5e5e5;
                border-radius: 6px;
                transition: all 0.15s;
            }}

            .refresh:hover {{
                background: #f5f5f4;
                color: #1a1a1a;
            }}

            table {{
                width: 100%;
                border-collapse: collapse;
            }}

            thead th {{
                font-size: 11px;
                font-weight: 600;
                color: #888;
                text-transform: uppercase;
                letter-spacing: 0.8px;
                padding: 10px 22px;
                text-align: left;
                background: #fafafa;
                border-bottom: 1px solid #e5e5e5;
            }}

            tbody tr {{
                border-bottom: 1px solid #f0f0f0;
                transition: background 0.1s;
            }}

            tbody tr:last-child {{ border-bottom: none; }}
            tbody tr:hover {{ background: #fafafa; }}

            tbody td {{
                padding: 13px 22px;
                font-size: 13px;
                color: #1a1a1a;
                font-family: 'Geist Mono', monospace;
            }}

            .muted {{
                color: #aaa !important;
                font-size: 12px !important;
            }}

            .empty {{
                text-align: center;
                padding: 48px;
                color: #aaa;
                font-family: 'Geist', sans-serif;
            }}
        </style>
        <script defer src="https://cdn.vercel-insights.com/v1/script.js"></script>
    </head>
    <body>
        <header>
            <div class=\"logo\">Bus<span>Board</span></div>
            <a href=\"/dashboard\" class=\"refresh\">View Reports</a>
        </header>

        <main>
            <div class=\"page-title\">Waitlist Dashboard</div>
            <div class=\"page-sub\">Most recent signups from the landing page</div>

            <div class=\"card\">
                <div class=\"card-header\">
                    <span class=\"card-title\">Waitlist Signups</span>
                    <a href=\"/waitlist-dashboard\" class=\"refresh\">Refresh</a>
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


if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
