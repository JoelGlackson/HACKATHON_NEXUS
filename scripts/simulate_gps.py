"""Development GPS simulator: pushes labeled 'simulated' breadcrumbs along an Indian corridor.

Usage (requires running backend + valid JWT token):
    python scripts/simulate_gps.py --shipment-id <UUID> --token <JWT_ACCESS_TOKEN>
"""
import argparse
import time
import requests

BENGALURU_TO_MYSURU = [
    (12.9716, 77.5946, "Bengaluru Hub (Demo)"),
    (12.8456, 77.4200, "Kengeri Bypass (Demo)"),
    (12.7150, 77.2810, "Ramanagara (Demo)"),
    (12.5218, 76.8951, "Mandya Highway (Demo)"),
    (12.2958, 76.6394, "Mysuru Depot (Demo)"),
]


def main():
    parser = argparse.ArgumentParser(description="NEXUS GPS Simulator (DEV ONLY — labeled simulated)")
    parser.add_argument("--api", default="http://127.0.0.1:8000/api/v1")
    parser.add_argument("--shipment-id", required=True)
    parser.add_argument("--token", required=True)
    parser.add_argument("--interval", type=float, default=3.0)
    args = parser.parse_args()

    url = f"{args.api.rstrip('/')}/shipments/{args.shipment_id}/gps-update/"
    headers = {"Authorization": f"Bearer {args.token}", "Content-Type": "application/json"}

    for lat, lng, label in BENGALURU_TO_MYSURU:
        payload = {
            "latitude": lat,
            "longitude": lng,
            "speed_kmh": 54.0,
            "location_name": label,
            "source": "simulated",
        }
        res = requests.post(url, json=payload, headers=headers, timeout=10)
        print(f"[{res.status_code}] {label} ({lat}, {lng})")
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
