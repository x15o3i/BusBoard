"""BusBoard Flask application package and factory."""

import os
import io
import csv
import json
import time
from datetime import datetime, timezone
from functools import wraps
from flask import (
    Flask, request, jsonify, render_template, send_from_directory,
    Response, session, redirect, url_for
)

try:
    from . import config
    from .bot import parse_message, process_message, send_message, classify_intent, send_broadcast
    from .database import (
        init_db, seed_routes,
        add_waitlist_entry, get_waitlist_entries, delete_waitlist_entry,
        get_all_reports, get_stats,
        log_message_request, get_message_logs, get_message_logs_stats,
        delete_message_log, get_all_message_logs_csv,
        get_broadcast_recipients, get_broadcast_stats,
        get_db_cursor, get_pool
    )
except ImportError:
    import config
    from bot import parse_message, process_message, send_message, classify_intent, send_broadcast
    from database import (
        init_db, seed_routes,
        add_waitlist_entry, get_waitlist_entries, delete_waitlist_entry,
        get_all_reports, get_stats,
        log_message_request, get_message_logs, get_message_logs_stats,
        delete_message_log, get_all_message_logs_csv,
        get_broadcast_recipients, get_broadcast_stats,
        get_db_cursor, get_pool
    )

from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[],
    storage_uri="memory://",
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

    # Initialize rate limiter
    limiter.init_app(app)

    # Initialize and seed database
    init_db()
    seed_routes()

    # ── Authentication Routes ─────────────────────────────────────

    @app.route("/login", methods=["GET", "POST"])
    @limiter.limit("5 per minute", methods=["POST"])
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

    @app.route("/favicon.ico")
    def favicon():
        return Response("", status=204, mimetype="image/x-icon")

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

    @app.route("/healthz")
    def healthz():
        start_time = time.perf_counter()
        db_connected = False
        db_error = None
        pool_info = None

        try:
            with get_db_cursor() as cur:
                cur.execute("SELECT 1")
                cur.fetchone()
            db_connected = True
            p = get_pool()
            pool_info = {
                "active": p is not None,
                "minconn": 2 if p else None,
                "maxconn": 10 if p else None,
            }
        except Exception as e:
            db_error = str(e)

        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
        meta_configured = bool(config.PHONE_NUMBER_ID and config.ACCESS_TOKEN and config.VERIFY_TOKEN)
        ors_configured = bool(config.ORS_API_KEY and config.ORS_API_KEY.strip())

        overall_healthy = db_connected and meta_configured and ors_configured
        status = "healthy" if overall_healthy else ("degraded" if db_connected else "unhealthy")

        payload = {
            "status": status,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "database": {
                "connected": db_connected,
                "latency_ms": latency_ms,
                "pool": pool_info,
            },
            "meta_api": {
                "configured": meta_configured,
                "phone_number_id": config.PHONE_NUMBER_ID if config.PHONE_NUMBER_ID else None,
            },
            "openrouteservice": {
                "configured": ors_configured,
            },
        }
        if db_error:
            payload["database"]["error"] = db_error

        http_code = 200 if db_connected else 503
        return jsonify(payload), http_code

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
    @limiter.exempt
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
    @limiter.exempt
    def receive_message():
        """Receive and process incoming messages from WhatsApp."""
        data = request.get_json(silent=True) or {}
        print(f"[DEBUG] Webhook payload: {data}")
        print(f"[DEBUG] Using PHONE_NUMBER_ID: {config.PHONE_NUMBER_ID}")
        print(f"[DEBUG] ACCESS_TOKEN prefix: {config.ACCESS_TOKEN[:20] if config.ACCESS_TOKEN else 'NONE'}...")
        sender, text = parse_message(data)

        if sender and text:
            print(f"[DEBUG] Processing from {sender}: '{text}'")
            intent = classify_intent(text)
            reply = ""
            status = "success"
            meta_msg_id = None

            try:
                reply = process_message(sender, text)
                res = send_message(sender, reply)
                print(f"[DEBUG] Meta API response: {res}")
                if isinstance(res, dict):
                    if "messages" in res and res["messages"]:
                        meta_msg_id = res["messages"][0].get("id")
                    if res.get("error"):
                        status = "meta_error"
                else:
                    status = "meta_error"
            except Exception as e:
                print(f"[ERROR] Failed processing message from {sender}: {e}")
                reply = f"Error processing message: {e}"
                status = "error"

            try:
                raw_payload_str = json.dumps(data)
            except Exception:
                raw_payload_str = str(data)

            try:
                log_message_request(
                    sender=sender,
                    message_text=text,
                    intent=intent,
                    reply_text=reply,
                    status=status,
                    meta_message_id=meta_msg_id,
                    raw_payload=raw_payload_str
                )
            except Exception as db_err:
                print(f"[ERROR] Failed saving message log to database: {db_err}")

        return jsonify({"status": "ok"}), 200

    # ── Waitlist Endpoints ────────────────────────────────────────

    @app.route("/waitlist", methods=["POST"])
    @limiter.limit("10 per hour")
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
                "unique_users": stats.get('total_users', stats.get('unique_users', 0)),
                "total_users": stats.get('total_users', stats.get('unique_users', 0)),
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

    # ── WhatsApp Message Logs Endpoints ───────────────────────────

    @app.route("/messages")
    @app.route("/message-logs")
    @requires_auth
    def message_logs():
        intent_filter = request.args.get("intent") or "all"
        search = request.args.get("q") or ""
        logs = get_message_logs(limit=200, intent_filter=intent_filter, search=search)
        stats = get_message_logs_stats()

        formatted_logs = []
        for row in logs:
            log_id, sender, message_text, intent, reply_text, status, meta_message_id, raw_payload, created_at = row
            masked = sender[:4] + "****" + sender[-2:] if len(sender) >= 6 else sender
            formatted_logs.append({
                "id": log_id,
                "sender": sender,
                "sender_masked": masked,
                "message_text": message_text,
                "intent": intent or "unrecognized",
                "reply_text": reply_text or "",
                "status": status or "received",
                "meta_message_id": meta_message_id or "—",
                "raw_payload": raw_payload or "{}",
                "created_at": str(created_at)[:19] if created_at else "—"
            })

        return render_template(
            "message_logs.html",
            logs=formatted_logs,
            stats=stats,
            current_intent=intent_filter,
            search_query=search
        )

    @app.route("/api/message-logs")
    @requires_auth
    def api_message_logs():
        intent_filter = request.args.get("intent") or "all"
        search = request.args.get("q") or ""
        logs = get_message_logs(limit=200, intent_filter=intent_filter, search=search)
        stats = get_message_logs_stats()

        formatted_logs = []
        for row in logs:
            log_id, sender, message_text, intent, reply_text, status, meta_message_id, raw_payload, created_at = row
            masked = sender[:4] + "****" + sender[-2:] if len(sender) >= 6 else sender
            formatted_logs.append({
                "id": log_id,
                "sender": sender,
                "sender_masked": masked,
                "message_text": message_text,
                "intent": intent or "unrecognized",
                "reply_text": reply_text or "",
                "status": status or "received",
                "meta_message_id": meta_message_id or "—",
                "raw_payload": raw_payload or "{}",
                "created_at": str(created_at)[:19] if created_at else "—"
            })

        return jsonify({
            "stats": stats,
            "logs": formatted_logs
        })

    @app.route("/messages/delete/<int:log_id>", methods=["POST"])
    @requires_auth
    def delete_message_log_route(log_id):
        deleted = delete_message_log(log_id)
        if request.headers.get("Accept") == "application/json" or request.is_json:
            return jsonify({"ok": deleted, "id": log_id}), 200 if deleted else 404
        return redirect(url_for("message_logs"))

    @app.route("/messages/export")
    @requires_auth
    def export_messages_csv():
        rows = get_all_message_logs_csv()
        si = io.StringIO()
        cw = csv.writer(si)
        cw.writerow(["ID", "Sender", "Inbound Message", "Intent", "Reply", "Status", "Meta Message ID", "Timestamp"])
        for r in rows:
            cw.writerow([
                r[0],
                r[1],
                r[2],
                r[3],
                r[4],
                r[5],
                r[6],
                str(r[7])[:19] if r[7] else ""
            ])

        output = si.getvalue()
        si.close()

        return Response(
            output,
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment; filename=busboard_wa_messages.csv"}
        )

    @app.route("/broadcast")
    @requires_auth
    def broadcast_view():
        stats = get_broadcast_stats()
        return render_template("broadcast.html", stats=stats)

    @app.route("/api/broadcast-stats")
    @requires_auth
    def api_broadcast_stats():
        return jsonify(get_broadcast_stats())

    @app.route("/api/broadcast", methods=["POST"])
    @requires_auth
    def api_broadcast():
        data = request.get_json(silent=True) or {}
        target = data.get("target", "24h")
        message = (data.get("message") or "").strip()
        custom_numbers_raw = (data.get("custom_numbers") or "").strip()

        if not message:
            return jsonify({"ok": False, "error": "Message text cannot be empty."}), 400

        recipients = []
        if target == "24h":
            recipients = get_broadcast_recipients(window_hours=24)
        elif target == "all":
            recipients = get_broadcast_recipients(window_hours=None)
        elif target == "custom":
            if not custom_numbers_raw:
                return jsonify({"ok": False, "error": "Please provide at least one phone number."}), 400
            for line in custom_numbers_raw.replace(",", "\n").split("\n"):
                clean = line.strip().replace(" ", "").replace("+", "").replace("-", "")
                if clean:
                    recipients.append(clean)
            recipients = list(set(recipients))
        else:
            return jsonify({"ok": False, "error": "Invalid broadcast target."}), 400

        if not recipients:
            return jsonify({"ok": False, "error": "No recipients found for the selected audience."}), 400

        results = send_broadcast(recipients, message)
        return jsonify({"ok": True, "results": results})

    # ── Error Handlers ────────────────────────────────────────────

    @app.errorhandler(429)
    def ratelimit_handler(e):
        if request.is_json or request.path.startswith("/api/") or request.path == "/waitlist":
            return jsonify({
                "ok": False,
                "error": "Rate limit exceeded",
                "message": "Too many requests. Please try again later.",
            }), 429
        return render_template("login.html", error="Too many attempts. Please try again in a minute."), 429

    return app
