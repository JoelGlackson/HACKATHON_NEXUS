"""Route optimization via documented OSRM API with transparent Haversine fallback (no live traffic)."""
from __future__ import annotations

import os
import requests

from shipments.views import haversine_km


def _nearest_neighbor_order(origin: dict, stops: list[dict]) -> list[dict]:
    remaining = list(stops)
    ordered = []
    curr_lat, curr_lng = float(origin["lat"]), float(origin["lng"])
    while remaining:
        # Factor priority gently (higher priority preferred earlier)
        prio_bonus = {"express": 0.72, "high": 0.85, "standard": 1.0, "low": 1.15}
        best_idx = 0
        best_cost = float("inf")
        for i, st in enumerate(remaining):
            d = haversine_km(curr_lat, curr_lng, st["lat"], st["lng"]) or 0.0
            cost = d * prio_bonus.get(st.get("priority", "standard"), 1.0)
            if cost < best_cost:
                best_cost = cost
                best_idx = i
        nxt = remaining.pop(best_idx)
        ordered.append(nxt)
        curr_lat, curr_lng = float(nxt["lat"]), float(nxt["lng"])
    return ordered


def optimize_delivery_route(origin: dict, stops: list[dict]) -> dict:
    """Return optimized sequence, distance in km, duration estimate, and geometry."""
    if not stops:
        return {
            "source": "no_stops",
            "traffic_included": False,
            "ordered_stops": [],
            "total_distance_km": 0.0,
            "estimated_duration_minutes": 0.0,
            "baseline_distance_km": 0.0,
            "distance_saved_km": 0.0,
            "geometry": [],
            "note": "No delivery stops supplied.",
        }

    # Baseline (original input order) straight-line road factor estimate
    def _chain_dist(seq: list[dict]) -> float:
        total = 0.0
        prev_lat, prev_lng = float(origin["lat"]), float(origin["lng"])
        for st in seq:
            d = haversine_km(prev_lat, prev_lng, st["lat"], st["lng"]) or 0.0
            total += d * 1.24  # Typical Indian highway curvature factor over air distance
            prev_lat, prev_lng = float(st["lat"]), float(st["lng"])
        return round(total, 2)

    baseline_km = _chain_dist(stops)
    ordered = _nearest_neighbor_order(origin, stops)
    fallback_km = _chain_dist(ordered)
    fallback_geom = [[float(origin["lat"]), float(origin["lng"])]] + [
        [float(s["lat"]), float(s["lng"])] for s in ordered
    ]

    osrm_base = os.environ.get("OSRM_BASE_URL", "https://router.project-osrm.org").rstrip("/")
    coords_str = ";".join(
        f"{float(pt['lng'])},{float(pt['lat'])}" for pt in [origin, *ordered]
    )

    try:
        resp = requests.get(
            f"{osrm_base}/route/v1/driving/{coords_str}",
            params={"overview": "full", "geometries": "geojson"},
            timeout=5,
        )
        if resp.status_code == 200:
            payload = resp.json()
            routes = payload.get("routes") or []
            if routes:
                r0 = routes[0]
                dist_km = round(float(r0["distance"]) / 1000.0, 2)
                dur_min = round(float(r0["duration"]) / 60.0, 1)
                geom = [[lat, lng] for lng, lat in r0["geometry"]["coordinates"]]
                return {
                    "source": "osrm_routing_estimate",
                    "traffic_included": False,
                    "ordered_stops": ordered,
                    "total_distance_km": dist_km,
                    "estimated_duration_minutes": dur_min,
                    "baseline_distance_km": baseline_km,
                    "distance_saved_km": round(max(baseline_km - dist_km, 0.0), 2),
                    "geometry": geom,
                    "note": "Real road distance & duration from OSRM (without live traffic data).",
                }
    except Exception:
        pass

    est_minutes = round((fallback_km / 48.0) * 60.0, 1)  # ~48 km/h avg Indian freight speed
    return {
        "source": "haversine_fallback_estimate",
        "traffic_included": False,
        "ordered_stops": ordered,
        "total_distance_km": fallback_km,
        "estimated_duration_minutes": est_minutes,
        "baseline_distance_km": baseline_km,
        "distance_saved_km": round(max(baseline_km - fallback_km, 0.0), 2),
        "geometry": fallback_geom,
        "note": "OSRM unavailable — showing estimated road distance using Haversine nearest-neighbor heuristic (without live traffic).",
    }
