"""Bot functionality for sending and parsing WhatsApp messages."""

import requests
import config
from database import log_report, get_recent_reports, get_stop_minutes, get_stop_order
from datetime import datetime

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


def get_realtime_travel(from_stop, to_stop):
    """Call ORS to get real driving time in minutes between two stops."""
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


def handle_board(sender, parts):
    if len(parts) < 3:
        return "To report boarding send: boarded [your stop] [destination]\nExample: boarded ikeja ikorodu"

    from_stop = parts[1].title()
    to_stop = parts[2].upper()
    route = to_stop

    if get_stop_minutes(from_stop, route) is None:
        return f"We don't recognise '{from_stop}' on the {to_stop} route yet."

    # abuse prevention
    from database import get_recent_user_report
    recent = get_recent_user_report(sender)
    if recent:
        last_report_time = datetime.strptime(recent[0], "%Y-%m-%d %H:%M:%S")
        seconds_since = (datetime.utcnow() - last_report_time).seconds
        minutes_since = seconds_since // 60
        wait = 10 - minutes_since
        return f"You already reported a bus {minutes_since} minute(s) ago. Please wait {wait} more minute(s) before reporting again."

    travel_minutes = get_realtime_travel(from_stop, to_stop)
    log_report(sender, from_stop, to_stop, route, travel_minutes)

    if travel_minutes:
        return f"Got it. Recorded a bus at {from_stop} heading to {to_stop}. Current travel time to {to_stop}: ~{travel_minutes} mins. Thanks for reporting!"
    else:
        return f"Got it. Recorded a bus at {from_stop} heading to {to_stop}. Thanks for reporting!"

def handle_query(sender, parts):
    if len(parts) < 2:
        return "To check a bus send: [your stop] [destination]\nExample: national theatre ikorodu"

    to_stop = parts[-1].upper()
    from_stop = " ".join(parts[:-1]).title()
    route = to_stop

    my_minutes = get_stop_minutes(from_stop, route)
    if my_minutes is None:
        return f"We don't recognise '{from_stop}' on the {to_stop} route yet."

    reports = get_recent_reports(route)
    if not reports:
        return f"No recent bus reports for the {to_stop} route. Be the first — board a bus and text: boarded [your stop] {to_stop.lower()}"

    candidates = []

    for reported_stop, timestamp, travel_minutes, reported_minutes in reports:
        minutes_since_report = (datetime.utcnow() - datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S")).seconds // 60

        if travel_minutes:
            minutes_remaining_to_destination = travel_minutes - minutes_since_report
            destination_minutes = get_stop_minutes(to_stop, route) or 0
            minutes_to_you = my_minutes - (get_stop_minutes(to_stop, route) - (minutes_remaining_to_destination - (get_stop_minutes(to_stop, route) - my_minutes)))
            # simpler: how far has bus traveled, is it behind or ahead of querying stop
            minutes_bus_has_traveled = minutes_since_report
            bus_position_minutes = reported_minutes + minutes_bus_has_traveled
            minutes_to_you = my_minutes - bus_position_minutes
        else:
            bus_position_minutes = reported_minutes + minutes_since_report
            minutes_to_you = my_minutes - bus_position_minutes

        if minutes_to_you >= 0:
            candidates.append((minutes_to_you, reported_stop))

    if not candidates:
        return f"All recent buses have already passed {from_stop} heading to {to_stop}. Waiting for new reports."

    candidates.sort(key=lambda x: x[0])
    closest_minutes, closest_stop = candidates[0]

    if len(candidates) > 1:
        second_minutes = candidates[1][0]
        if closest_minutes == 0:
            return (f"🚌 A bus is arriving at {from_stop} now (boarded at {closest_stop}).\n"
                    f"Another bus is {second_minutes} minute(s) behind.")
        return (f"🚌 Next bus to {to_stop}: ~{closest_minutes} minute(s) away from {from_stop} (boarded at {closest_stop}).\n"
                f"Another bus is {second_minutes} minute(s) away.")
    else:
        if closest_minutes == 0:
            return f"🚌 A bus is arriving at {from_stop} now."
        return f"🚌 Next bus to {to_stop}: ~{closest_minutes} minute(s) away from {from_stop}."
    

def process_message(sender, text):
    parts = text.strip().lower().split()

    if not parts:
        return get_help()

    if parts[0] == "boarded":
        return handle_board(sender, parts)
    elif parts[0] == "routes":
        return handle_routes()
    elif parts[0] == "help":
        return get_help()
    else:
        return handle_query(sender, parts)


def get_help():
    return (
        "Welcome to BusBoard 🚌\n\n"
        "Commands:\n"
        "1. Report a bus:\n"
        "   boarded [your stop] [destination]\n"
        "   Example: boarded ikeja ikorodu\n\n"
        "2. Check next bus:\n"
        "   [your stop] [destination]\n"
        "   Example: ojota ikorodu\n\n"
        "3. routes - see all routes and stops\n\n"
        "4. help - show this message"
    )
def handle_routes():
    from database import get_all_routes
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
    message += "\nTo board: boarded [stop] [route]"
    message += "\nExample: boarded ikeja ikorodu"
    return message