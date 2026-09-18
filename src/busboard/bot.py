"""Bot functionality for sending and parsing WhatsApp messages."""

import requests
from datetime import datetime, timezone, timedelta

import json
import time

try:
    from . import config
    from .database import (
        log_report, get_recent_reports, get_stop_minutes, get_stop_order,
        get_next_stop, is_new_user, has_seen_user, mark_user_seen,
        get_distinct_routes, get_all_stop_names, get_all_routes, delete_user_data,
        log_message_request
    )
except ImportError:
    import config
    from database import (
        log_report, get_recent_reports, get_stop_minutes, get_stop_order,
        get_next_stop, is_new_user, has_seen_user, mark_user_seen,
        get_distinct_routes, get_all_stop_names, get_all_routes, delete_user_data,
        log_message_request
    )

# ---------------------------------------------------------------------------
# Fare configuration (hardcoded per PRD — no external API)
# ---------------------------------------------------------------------------
FARE_BASE = 100          # ₦ — minimum fare for any journey
FARE_PER_STOP = 50       # ₦ — added for each additional stop beyond the first

# ---------------------------------------------------------------------------
# Peak hour windows (WAT = UTC+1, 24-hour format)
# ---------------------------------------------------------------------------
PEAK_MORNING_START = (6, 30)   # 06:30
PEAK_MORNING_END   = (9,  0)   # 09:00
PEAK_EVENING_START = (16, 30)  # 16:30
PEAK_EVENING_END   = (19, 30)  # 19:30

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


def is_peak_hour():
    """Return True if the current WAT time falls within a weekday peak window."""
    wat = datetime.now(timezone(timedelta(hours=1)))
    if wat.weekday() >= 5:   # Saturday=5, Sunday=6
        return False
    h, m = wat.hour, wat.minute
    in_morning = (
        (h, m) >= PEAK_MORNING_START and (h, m) < PEAK_MORNING_END
    )
    in_evening = (
        (h, m) >= PEAK_EVENING_START and (h, m) < PEAK_EVENING_END
    )
    return in_morning or in_evening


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
    all_routes = get_distinct_routes()

    for route in all_routes:
        f_mins = get_stop_minutes(from_stop, route)
        t_mins = get_stop_minutes(to_stop, route)
        if f_mins is not None and t_mins is not None and f_mins < t_mins:
            return route

    return None


def suggest_stop(input_stop):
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


def handle_fare(parts):
    """Return a naira fare estimate for a stop pair."""
    if len(parts) < 3:
        return (
            "To check a fare send: fare [your stop] [destination]\n"
            "Example: fare ikeja ikorodu"
        )

    from_stop = parts[1].title()
    to_stop   = " ".join(parts[2:]).title()

    route = resolve_route(from_stop, to_stop)
    if route is None:
        suggestions = suggest_stop(from_stop)
        if suggestions:
            options = ", ".join(suggestions)
            return f"We don't recognise '{from_stop}'. Did you mean: {options}?"
        return f"We don't recognise that route. Text 'routes' to see all available stops."

    from_order = get_stop_order(from_stop, route)
    to_order   = get_stop_order(to_stop, route)

    if from_order is None or to_order is None:
        return "Unable to calculate fare for that route."

    stops_travelled = abs(to_order - from_order)
    fare = FARE_BASE + (stops_travelled * FARE_PER_STOP)

    return (
        f"🎟️ Estimated fare: {from_stop} → {to_stop}\n"
        f"   Route: {route}\n"
        f"   Stops: {stops_travelled + 1}\n"
        f"   Fare:  ₦{fare:,}\n"
        f"\n(Estimate only — actual fare may vary)"
    )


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
        # Handle datetime object or string format
        if isinstance(timestamp, str):
            dt = datetime.strptime(timestamp.split(".")[0], "%Y-%m-%d %H:%M:%S")
        else:
            dt = timestamp
        minutes_since_report = int((datetime.utcnow() - dt).total_seconds() // 60)
        bus_position_minutes = reported_minutes + minutes_since_report
        minutes_to_you = my_minutes - bus_position_minutes

        if minutes_to_you >= 0:
            candidates.append((minutes_to_you, reported_stop))

    if not candidates:
        return f"All recent buses have already passed {from_stop}. Waiting for new reports."

    candidates.sort(key=lambda x: x[0])
    closest_minutes, closest_stop = candidates[0]

    peak_warning = (
        "\n\n⚠️ Peak hours — expect delays. ETAs may be longer than shown."
        if is_peak_hour() else ""
    )

    if len(candidates) > 1:
        second_minutes = candidates[1][0]
        if closest_minutes == 0:
            return (
                f"🚌 A bus is arriving at {from_stop} now (boarded at {closest_stop}).\n"
                f"Another bus is {second_minutes} minute(s) behind."
                f"{peak_warning}"
            )
        return (
            f"🚌 Next bus to {to_stop}: ~{closest_minutes} minute(s) away from {from_stop} "
            f"(boarded at {closest_stop}).\n"
            f"Another bus is {second_minutes} minute(s) away."
            f"{peak_warning}"
        )
    else:
        if closest_minutes == 0:
            return f"🚌 A bus is arriving at {from_stop} now.{peak_warning}"
        return f"🚌 Next bus to {to_stop}: ~{closest_minutes} minute(s) away from {from_stop}.{peak_warning}"


def handle_routes():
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


def get_new_user_welcome():
    return (
        "👋 Welcome to BusBoard! 🚌\n"
        "Your crowd-sourced Lagos bus tracker. When you board, you report; when you wait, you track!\n\n"
        "Quick Commands:\n"
        "📍 Next bus: [stop] [destination] (e.g. ojota ikorodu)\n"
        "🚌 Boarded: boarded [stop] [destination]\n"
        "🎟️ Fare check: fare [stop] [destination]\n"
        "🗺️ Routes: routes\n"
        "❓ Help: help\n\n"
        "─────────────────────\n\n"
    )


def classify_intent(text):
    """Classify the user's intent based on the message text."""
    if not text or not str(text).strip():
        return "unknown"

    raw_lower = str(text).strip().lower()
    parts = raw_lower.split()

    if not parts:
        return "unknown"

    if raw_lower in ("hi", "hello", "hey", "start", "menu", "info", "help"):
        return "help"
    elif parts[0] == "boarded":
        return "boarded"
    elif parts[0] == "fare":
        return "fare"
    elif parts[0] in ("routes", "route"):
        return "routes"
    elif raw_lower in ("delete my data", "delete data", "delete"):
        return "delete_data"
    elif len(parts) >= 2:
        return "eta_query"
    else:
        return "unrecognized"


def process_message(sender, text):
    parts = text.strip().lower().split()
    raw_lower = text.strip().lower()

    if not parts:
        return get_help()

    is_first_time = not has_seen_user(sender)
    if is_first_time:
        mark_user_seen(sender)

    # Check if this message is a basic greeting or help request
    is_greeting = raw_lower in ("hi", "hello", "hey", "start", "menu", "info", "help")

    # If first time user sent a generic greeting or help:
    if is_first_time and is_greeting:
        return (
            "👋 Welcome to BusBoard! 🚌\n\n"
            "BusBoard is a crowd-sourced bus tracker for Lagos. When riders text when they board a bus, "
            "it calculates live arrival times (ETAs) and fares for everyone along that route!\n\n"
            "📖 How to use:\n\n"
            "1. Check next bus:\n"
            "   [your stop] [destination]\n"
            "   Example: ojota ikorodu\n\n"
            "2. Report a bus you've boarded (helps others!):\n"
            "   boarded [your stop] [destination]\n"
            "   Example: boarded ikeja ikorodu\n\n"
            "3. Check fare estimates:\n"
            "   fare [stop] [destination]\n"
            "   Example: fare ikeja ikorodu\n\n"
            "4. View all routes & stops:\n"
            "   routes\n\n"
            "5. Show help menu:\n"
            "   help\n\n"
            "Give it a try! Send your stop and destination to find the next bus."
        )

    # Process standard commands / queries
    if raw_lower in ("hi", "hello", "hey", "start", "menu"):
        return get_help()
    elif parts[0] == "boarded":
        reply = handle_board(sender, parts)
    elif parts[0] == "fare":
        reply = handle_fare(parts)
    elif parts[0] == "routes":
        reply = handle_routes()
    elif parts[0] == "help":
        reply = get_help()
    elif raw_lower in ("delete my data", "delete data", "delete"):
        deleted = delete_user_data(sender)
        if deleted > 0:
            return (
                f"✅ Done! We've deleted {deleted} report(s) and your user profile.\n\n"
                "Your data has been permanently removed from BusBoard's database.\n"
                "You can continue using BusBoard at any time."
            )
        else:
            return (
                "ℹ️ No data found for your number — nothing to delete.\n\n"
                "If you believe this is an error, please try again or contact us."
            )
    else:
        reply = handle_query(sender, parts)

    if is_first_time:
        return get_new_user_welcome() + reply
    return reply


def get_help():
    return (
        "🚌 What is BusBoard?\n"
        "BusBoard is a crowd-sourced bus tracker for Lagos. When commuters report when they board a bus, "
        "BusBoard calculates real-time arrival estimates (ETAs) and fares for everyone along that route!\n\n"
        "📖 Commands:\n"
        "1. Check next bus:\n"
        "   [your stop] [destination]\n"
        "   Example: ojota ikorodu\n\n"
        "2. Report a bus you've boarded:\n"
        "   boarded [your stop] [destination]\n"
        "   Example: boarded ikeja ikorodu\n\n"
        "3. Check fare estimates:\n"
        "   fare [stop] [destination]\n"
        "   Example: fare ikeja ikorodu\n\n"
        "4. View all routes & stops:\n"
        "   routes\n\n"
        "5. Show this menu:\n"
        "   help\n\n"
        "6. Delete your data:\n"
        "   delete my data"
    )


def send_broadcast(recipients, message_text):
    """
    Send a broadcast text message to a list of recipient phone numbers.
    Logs each attempt into message_logs with intent='broadcast'.
    """
    results = {
        "total": len(recipients),
        "success": 0,
        "failed": 0,
        "details": []
    }

    for phone in recipients:
        phone = phone.strip()
        if not phone:
            continue
        try:
            res = send_message(phone, message_text)
            meta_id = None
            if isinstance(res, dict) and "messages" in res and res["messages"]:
                meta_id = res["messages"][0]["id"]
                status = "sent"
                results["success"] += 1
                results["details"].append({
                    "phone": phone,
                    "status": "sent",
                    "id": meta_id
                })
            else:
                err_msg = res.get("error", {}).get("message", "Unknown error") if isinstance(res, dict) else str(res)
                status = "failed"
                results["failed"] += 1
                results["details"].append({
                    "phone": phone,
                    "status": "failed",
                    "error": err_msg
                })

            log_message_request(
                sender=phone,
                message_text="[BROADCAST ANNOUNCEMENT]",
                intent="broadcast",
                reply_text=message_text,
                status=status,
                meta_message_id=meta_id,
                raw_payload=json.dumps(res) if isinstance(res, dict) else str(res)
            )

        except Exception as e:
            results["failed"] += 1
            results["details"].append({
                "phone": phone,
                "status": "failed",
                "error": str(e)
            })

        # Mild rate limiting: 50ms between sends
        time.sleep(0.05)

    return results
