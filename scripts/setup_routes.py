"""Fetch real travel times between stops using OpenRouteService."""

import sys
import os
import time
import requests

# Ensure project root is in sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config

ROUTES = {
    "IKORODU": [
        ("Ikeja",           3.3360, 6.5956),
        ("Ketu",            3.3900, 6.5700),
        ("Ojota",           3.3800, 6.5600),
        ("Mile 12",         3.3900, 6.6000),
        ("Ikorodu",         3.5200, 6.6100),
    ],
    "CMS": [
        ("Ikeja",           3.3360, 6.5956),
        ("Oshodi",          3.3300, 6.5550),
        ("Mushin",          3.3500, 6.5300),
        ("Yaba",            3.3700, 6.5050),
        ("Ojuelegba",       3.3583, 6.5022),
        ("National Theatre",3.3750, 6.4969),
        ("CMS",             3.3903, 6.4541),
    ],
    "AYOBO": [
        ("Ikeja",           3.3360, 6.5956),
        ("Agege",           3.3100, 6.6200),
        ("Ayobo",           3.2700, 6.6400),
    ],
    "ABULE EGBA": [
        ("Ikeja",           3.3360, 6.5956),
        ("Agege",           3.3100, 6.6200),
        ("Abule Egba",      3.2700, 6.6300),
    ],
    "IKEJA-FROM-IKORODU": [
        ("Ikorodu",         3.5200, 6.6100),
        ("Mile 12",         3.3900, 6.6000),
        ("Ojota",           3.3800, 6.5600),
        ("Ketu",            3.3900, 6.5700),
        ("Ikeja",           3.3360, 6.5956),
    ],
    "IKEJA-FROM-CMS": [
        ("CMS",             3.3903, 6.4541),
        ("National Theatre", 3.3750, 6.4969),
        ("Ojuelegba",       3.3583, 6.5022),
        ("Yaba",            3.3700, 6.5050),
        ("Mushin",          3.3500, 6.5300),
        ("Oshodi",          3.3300, 6.5550),
        ("Ikeja",           3.3360, 6.5956),
    ],
    "IKEJA-FROM-AYOBO": [
        ("Ayobo",           3.2700, 6.6400),
        ("Agege",           3.3100, 6.6200),
        ("Ikeja",           3.3360, 6.5956),
    ],
    "IKEJA-FROM-ABULE EGBA": [
        ("Abule Egba",      3.2700, 6.6300),
        ("Agege",           3.3100, 6.6200),
        ("Ikeja",           3.3360, 6.5956),
    ],
}


def get_travel_time(from_coords: tuple, to_coords: tuple) -> int:
    """Fetch travel time between two coordinates using OpenRouteService.

    Args:
        from_coords: Tuple of (longitude, latitude) for origin.
        to_coords: Tuple of (longitude, latitude) for destination.

    Returns:
        Travel time in minutes, or None if request fails.
    """
    # Sleep to avoid rate limits (OpenRouteService has a 40 req/min limit for free tier)
    time.sleep(1.5)
    
    url = "https://api.openrouteservice.org/v2/directions/driving-car"
    headers = {
        "Authorization": config.ORS_API_KEY,
        "Content-Type": "application/json",
    }
    payload = {
        "coordinates": [
            [from_coords[0], from_coords[1]],
            [to_coords[0], to_coords[1]],
        ]
    }
    try:
        response = requests.post(url, headers=headers, json=payload)
        if response.status_code != 200:
            print(f"  API Error: Status {response.status_code} - {response.text}")
            return None
        
        data = response.json()
        if not isinstance(data, dict) or "routes" not in data:
            print(f"  Unexpected API Response format: {data}")
            return None
            
        seconds = data["routes"][0]["summary"]["duration"]
        return round(seconds / 60)
    except Exception as e:
        print(f"  Error: {e}")
        return None


def update_routes() -> None:
    """Fetch real travel times for all routes and update the database."""
    new_route_data = []  # List of tuples: (stop_name, route_name, index, minutes)
    routes_to_delete = set()

    for route_name, stops in ROUTES.items():
        print(f"\nProcessing route: {route_name}")
        origin_coords = (stops[0][1], stops[0][2])
        routes_to_delete.add(route_name)

        for index, (stop_name, lon, lat) in enumerate(stops):
            if index == 0:
                minutes = 0
            else:
                minutes = get_travel_time(origin_coords, (lon, lat))
                if minutes is None:
                    print(f"  Skipping {stop_name}")
                    continue

            new_route_data.append((stop_name, route_name, index, minutes))
            print(f"  {stop_name}: {minutes} mins from {stops[0][0]}")

    # Write to database in a single fast transaction
    print("\nSaving updated routes to database...")
    try:
        import database
        conn = database.get_connection()
        cursor = conn.cursor()
        
        for route_name in routes_to_delete:
            cursor.execute("DELETE FROM routes WHERE route = %s", (route_name,))
            
        cursor.executemany(
            "INSERT INTO routes (stop_name, route, order_index, minutes_from_start) VALUES (%s, %s, %s, %s)",
            new_route_data
        )
        conn.commit()
        cursor.close()
        print("Database updated successfully.")
    except Exception as e:
        print(f"Error updating database: {e}")
    finally:
        if 'conn' in locals():
            conn.close()

    print("\nAll routes updated.")


if __name__ == "__main__":
    update_routes()