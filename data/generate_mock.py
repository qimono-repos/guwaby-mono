#!/usr/bin/env python3
"""Generate mock pet location data for the GUWABY demo.

Creates 7 pets with location waypoints and 7 days of GPS traces
with realistic time-correlated movement patterns.

Usage: python generate_mock.py > mock_pets.json
"""

from __future__ import annotations

import json
import random
from datetime import datetime, timedelta


def generate() -> dict:
    random.seed(42)

    # Base coordinates — somewhere pet-friendly (Austin, TX area)
    base_lat, base_lng = 30.2672, -97.7431

    pets = [
        {
            "id": "luna",
            "name": "Luna",
            "species": "cat",
            "breed": "Siamese",
            "owner": "Alice",
            "waypoints": {
                "home": {"lat": base_lat + 0.0005, "lng": base_lng - 0.0003},
                "park": {"lat": base_lat + 0.0030, "lng": base_lng + 0.0020},
                "vet": {"lat": base_lat - 0.0015, "lng": base_lng + 0.0040},
            },
            "routine": {"home": [0, 1, 2, 3, 4, 5, 6, 22, 23], "park": [10, 11, 16, 17], "vet": []},
        },
        {
            "id": "max",
            "name": "Max",
            "species": "dog",
            "breed": "Golden Retriever",
            "owner": "Bob",
            "waypoints": {
                "home": {"lat": base_lat + 0.0010, "lng": base_lng + 0.0010},
                "park": {"lat": base_lat + 0.0040, "lng": base_lng - 0.0010},
                "vet": {"lat": base_lat - 0.0005, "lng": base_lng + 0.0025},
            },
            "routine": {"home": [0, 1, 2, 3, 4, 5, 6, 23], "park": [7, 8, 9, 17, 18], "vet": [14]},
        },
        {
            "id": "milo",
            "name": "Milo",
            "species": "cat",
            "breed": "Maine Coon",
            "owner": "Carol",
            "waypoints": {
                "home": {"lat": base_lat - 0.0008, "lng": base_lng - 0.0015},
                "park": {"lat": base_lat + 0.0015, "lng": base_lng + 0.0030},
                "vet": {"lat": base_lat + 0.0020, "lng": base_lng - 0.0005},
            },
            "routine": {"home": [0, 1, 2, 3, 4, 5, 6, 21, 22, 23], "park": [12, 13, 15], "vet": []},
        },
        {
            "id": "bella",
            "name": "Bella",
            "species": "dog",
            "breed": "French Bulldog",
            "owner": "Dave",
            "waypoints": {
                "home": {"lat": base_lat + 0.0020, "lng": base_lng + 0.0005},
                "park": {"lat": base_lat - 0.0010, "lng": base_lng + 0.0035},
                "vet": {"lat": base_lat + 0.0005, "lng": base_lng - 0.0020},
            },
            "routine": {"home": [0, 1, 2, 3, 4, 5, 6, 22, 23], "park": [8, 9, 10, 16, 17], "vet": [11]},
        },
        {
            "id": "oliver",
            "name": "Oliver",
            "species": "cat",
            "breed": "British Shorthair",
            "owner": "Eve",
            "waypoints": {
                "home": {"lat": base_lat - 0.0012, "lng": base_lng + 0.0018},
                "park": {"lat": base_lat + 0.0025, "lng": base_lng - 0.0008},
                "vet": {"lat": base_lat - 0.0005, "lng": base_lng + 0.0045},
            },
            "routine": {"home": [0, 1, 2, 3, 4, 5, 6, 20, 21, 22, 23], "park": [13, 14], "vet": []},
        },
        {
            "id": "charlie",
            "name": "Charlie",
            "species": "dog",
            "breed": "Labrador",
            "owner": "Frank",
            "waypoints": {
                "home": {"lat": base_lat + 0.0008, "lng": base_lng - 0.0012},
                "park": {"lat": base_lat + 0.0035, "lng": base_lng + 0.0025},
                "vet": {"lat": base_lat - 0.0020, "lng": base_lng - 0.0005},
            },
            "routine": {"home": [0, 1, 2, 3, 4, 5, 6, 23], "park": [6, 7, 8, 17, 18, 19], "vet": [10, 11]},
        },
        {
            "id": "cleo",
            "name": "Cleo",
            "species": "cat",
            "breed": "Bengal",
            "owner": "Grace",
            "waypoints": {
                "home": {"lat": base_lat - 0.0005, "lng": base_lng - 0.0008},
                "park": {"lat": base_lat + 0.0020, "lng": base_lng + 0.0015},
                "vet": {"lat": base_lat + 0.0010, "lng": base_lng - 0.0025},
            },
            "routine": {"home": [0, 1, 2, 3, 4, 5, 6, 21, 22, 23], "park": [14, 15, 16], "vet": []},
        },
    ]

    locations = []
    start_date = datetime(2026, 8, 20, 0, 0, 0)

    for pet in pets:
        waypoints = pet["waypoints"]
        routine = pet["routine"]

        for day in range(7):
            date = start_date + timedelta(days=day)
            for hour in range(24):
                # Determine which zone the pet is in
                zone = "home"  # default
                if hour in routine.get("park", []):
                    zone = "park"
                elif hour in routine.get("vet", []):
                    zone = "vet"

                # Add some randomness — 20% chance of being in a different zone
                if random.random() < 0.2:
                    zones = list(waypoints.keys())
                    zone = random.choice(zones)

                # Generate 1-3 location samples per hour
                n_samples = random.randint(1, 3)
                for _ in range(n_samples):
                    wp = waypoints[zone]
                    # Gaussian noise around the waypoint (small radius)
                    lat = wp["lat"] + random.gauss(0, 0.0002)
                    lng = wp["lng"] + random.gauss(0, 0.0002)
                    minute = random.randint(0, 59)
                    ts = date.replace(hour=hour, minute=minute, second=random.randint(0, 59))

                    locations.append(
                        {
                            "pet_id": pet["id"],
                            "lat": round(lat, 6),
                            "lng": round(lng, 6),
                            "timestamp": ts.isoformat(),
                            "zone": zone,
                        }
                    )

    # Remove internal fields not needed in DB
    db_pets = [
        {k: v for k, v in pet.items() if k != "routine"}
        for pet in pets
    ]

    return {"pets": db_pets, "locations": locations}


if __name__ == "__main__":
    data = generate()
    print(json.dumps(data, indent=2))
