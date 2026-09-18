"""BusBoard Flask application package and factory."""

import os
import io
import csv
from functools import wraps
from flask import (
    Flask, request, jsonify, render_template, send_from_directory,
    Response, session, redirect, url_for
)

try:
    from . import config
    from .bot import parse_message, process_message, send_message
    from .database import (
        init_db, seed_routes,
        add_waitlist_entry, get_waitlist_entries, delete_waitlist_entry,
        get_all_reports, get_stats
    )
except ImportError:
    import config
    from bot import parse_message, process_message, send_message
    from database import (
        init_db, seed_routes,
        add_waitlist_entry, get_waitlist_entries, delete_waitlist_entry,
        get_all_reports, get_stats
    )


def check_auth(username, password):
    """Check if a username / password combination is valid."""
    return username == config.ADMIN_USERNAME and password == config.ADMIN_PASSWORD


def authenticate():
    """Send a 401 response that enables HTTP basic auth."""
    return Response(
        'Could not verify your access level for that URL.\n'
        'You have to login with proper credentials', 401,
        {'WWW-Authenticate': 'Basic realm="BusBoard Admin"'}
    )


def is_authenticated():
    """Check if request is authenticated via session or HTTP Basic Auth."""
    if session.get("authenticated") is True:
        return True
    auth = request.authorization
    if auth and check_auth(auth.username, auth.password):
        return True
    return False


def requires_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not is_authenticated():
            # If the request is an API request, wants JSON, or supplied Basic Auth header, return 401
            is_api = (
                request.path.startswith("/api/")
                or request.is_json
                or request.headers.get("Accept") == "application/json"
                or request.authorization is not None
            )
            if is_api:
                return authenticate()
            # Browser visits redirect to the custom login page
            return redirect(url_for("login", next=request.path))
        return f(*args, **kwargs)
    return decorated


def create_app():
    """Application factory for BusBoard."""
    root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    template_dir = os.path.join(root_dir, "templates")
    static_dir = os.path.join(root_dir, "static")

    app = Flask(
        __name__,
        template_folder=template_dir,
        static_folder=static_dir,
        static_url_path="/static"
    )

    # Configure session secret key
    app.secret_key = os.getenv("SECRET_KEY", "busboard_admin_session_secret_2026_lagos")

    # Initialize and seed database
    init_db()
    seed_routes()

    # ── Authentication Routes ─────────────────────────────────────

    @app.route("/login", methods=["GET", "POST"])
    def login():
        next_url = request.args.get("next") or request.form.get("next") or "/dashboard"
        error = None

        if request.method == "POST":
            username = (request.form.get("username") or "").strip()
            password = (request.form.get("password") or "").strip()

            if check_auth(username, password):
                session["authenticated"] = True
                # Sanitize next_url against open redirect vulnerabilities
                if not next_url.startswith("/") or next_url.startswith("//"):
                    next_url = "/dashboard"
                return redirect(next_url)
            else:
                error = "Invalid username or password. Please try again."

        # If already logged in, redirect directly to dashboard
        if session.get("authenticated") is True:
            return redirect("/dashboard")

        return render_template("login.html", error=error, next_url=next_url)

    @app.route("/logout")
    def logout():
        session.clear()
        return redirect("/login")

    # ── Landing Page & Backward-Compatible Static Routes ──────────

    @app.route("/")
    def landing_page():
        return render_template("index.html")

    @app.route("/style.css")
    def style_css():
        return send_from_directory(os.path.join(static_dir, "css"), "style.css")

    @app.route("/dashboard.css")
    def dashboard_css():
        return send_from_directory(os.path.join(static_dir, "css"), "dashboard.css")

    @app.route("/main.js")
    def main_js():
        return send_from_directory(os.path.join(static_dir, "js"), "main.js")

    # ── Compliance & Utility Pages ────────────────────────────────

    @app.route("/privacy")
    def privacy():
        return render_template("privacy.html")

    @app.route("/delete-data")
    def delete_data():
        return render_template("delete_data.html")

    @app.route("/debug-env")
    @requires_auth
    def debug_env():
        return jsonify({
            "PHONE_NUMBER_ID": config.PHONE_NUMBER_ID,
            "ACCESS_TOKEN_PREFIX": config.ACCESS_TOKEN[:20] + "..." if config.ACCESS_TOKEN else "NOT_SET",
            "VERIFY_TOKEN": config.VERIFY_TOKEN,
            "DATABASE_URL_SET": bool(config.DATABASE_URL),
            "ENV_PHONE_NUMBER_ID": os.environ.get("PHONE_NUMBER_ID", "NOT_SET"),
        })

    # ── WhatsApp Webhook Endpoints ────────────────────────────────

    @app.route("/webhook", methods=["GET"])
    def verify_webhook():
        """Verify webhook token for Meta / Facebook Messenger."""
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
        print(f"[DEBUG] ACCESS_TOKEN prefix: {config.ACCESS_TOKEN[:20] if config.ACCESS_TOKEN else 'NONE'}...")
        sender, text = parse_message(data)

        if sender and text:
            print(f"[DEBUG] Processing from {sender}: '{text}'")
            reply = process_message(sender, text)
            res = send_message(sender, reply)
            print(f"[DEBUG] Meta API response: {res}")

        return jsonify({"status": "ok"}), 200

    # ── Waitlist Endpoints ────────────────────────────────────────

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

    @app.route("/waitlist/delete/<int:entry_id>", methods=["POST"])
    @requires_auth
    def delete_waitlist(entry_id):
        deleted = delete_waitlist_entry(entry_id)
        if request.headers.get("Accept") == "application/json" or request.is_json:
            return jsonify({"ok": deleted, "id": entry_id}), 200 if deleted else 404
        return redirect("/waitlist-dashboard")

    # ── Dashboards & Admin Endpoints ──────────────────────────────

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
        unique_routes = sorted(list(set(r[3] for r in reports)))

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

        return render_template(
            "dashboard.html",
            stats=stats,
            reports=reports_data,
            unique_routes=unique_routes
        )

    @app.route("/waitlist-dashboard")
    @requires_auth
    def waitlist_dashboard():
        entries = get_waitlist_entries()
        return render_template("waitlist_dashboard.html", entries=entries)

    @app.route("/waitlist-export")
    @requires_auth
    def waitlist_export():
        entries = get_waitlist_entries()
        si = io.StringIO()
        cw = csv.writer(si)
        cw.writerow(["Name", "Contact", "Email", "Source", "Signed Up"])
        for entry in entries:
            # entry is (id, name, contact, email, source, created_at)
            # exclude id from exported CSV
            cw.writerow(entry[1:])

        output = si.getvalue()
        si.close()

        return Response(
            output,
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment; filename=busboard_waitlist.csv"}
        )

    return app
