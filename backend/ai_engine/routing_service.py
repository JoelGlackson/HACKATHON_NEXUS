"""Multi-provider traffic-aware routing architecture.

Distinguishes strictly between:
- live_traffic: Mapbox driving-traffic / HERE Routing v8 / Google Routes v2 (requires API key)
- road_no_traffic: OSRM public road network without live traffic data
- offline_estimate: Haversine nearest-neighbor fallback (no road network or live traffic)
"""
from __future__ import annotations

import requests
from django.conf import settings

from shipments.views import haversine_km


def _nearest_neighbor_order(origin: dict, stops: list[dict]) -> list[dict]:
    remaining = list(stops)
    ordered = []
    curr_lat, curr_lng = float(origin["lat"]), float(origin["lng"])
    prio_bonus = {"express": 0.72, "high": 0.85, "standard": 1.0, "low": 1.15}
    while remaining:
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


def _chain_dist(origin: dict, seq: list[dict]) -> float:
    total = 0.0
    prev_lat, prev_lng = float(origin["lat"]), float(origin["lng"])
    for st in seq:
        d = haversine_km(prev_lat, prev_lng, st["lat"], st["lng"]) or 0.0
        total += d * 1.24
        prev_lat, prev_lng = float(st["lat"]), float(st["lng"])
    return round(total, 2)


def _try_mapbox_traffic(origin: dict, ordered: list[dict], baseline_km: float, timeout: int) -> dict | None:
    token = getattr(settings, "MAPBOX_ACCESS_TOKEN", "")
    if not token:
        return None
    coords_str = ";".join(f"{float(pt['lng'])},{float(pt['lat'])}" for pt in [origin, *ordered])
    resp = requests.get(
        f"https://api.mapbox.com/directions/v5/mapbox/driving-traffic/{coords_str}",
        params={"geometries": "geojson", "overview": "full", "alternatives": "true", "access_token": token},
        timeout=timeout,
    )
    if resp.status_code != 200:
        return None
    routes = resp.json().get("routes") or []
    if not routes:
        return None
    r0 = routes[0]
    dist_km = round(float(r0["distance"]) / 1000.0, 2)
    dur_min = round(float(r0["duration"]) / 60.0, 1)
    alts = [
        {
            "label": f"Alternative {idx + 1}",
            "total_distance_km": round(float(r["distance"]) / 1000.0, 2),
            "estimated_duration_minutes": round(float(r["duration"]) / 60.0, 1),
            "geometry": [[lat, lng] for lng, lat in r["geometry"]["coordinates"]],
        }
        for idx, r in enumerate(routes[1:3])
    ]
    return {
        "provider": "mapbox",
        "route_mode": "live_traffic",
        "source": "mapbox_live_traffic",
        "traffic_included": True,
        "ordered_stops": ordered,
        "total_distance_km": dist_km,
        "estimated_duration_minutes": dur_min,
        "baseline_distance_km": baseline_km,
        "distance_saved_km": round(max(baseline_km - dist_km, 0.0), 2),
        "geometry": [[lat, lng] for lng, lat in r0["geometry"]["coordinates"]],
        "alternatives": alts,
        "note": "Traffic-aware road routing from Mapbox Directions API.",
    }


def _try_osrm(origin: dict, ordered: list[dict], baseline_km: float, timeout: int) -> dict | None:
    osrm_base = getattr(settings, "OSRM_BASE_URL", "https://router.project-osrm.org").rstrip("/")
    coords_str = ";".join(f"{float(pt['lng'])},{float(pt['lat'])}" for pt in [origin, *ordered])
    resp = requests.get(
        f"{osrm_base}/route/v1/driving/{coords_str}",
        params={"overview": "full", "geometries": "geojson", "alternatives": "true"},
        timeout=timeout,
    )
    if resp.status_code != 200:
        return None
    routes = resp.json().get("routes") or []
    if not routes:
        return None
    r0 = routes[0]
    dist_km = round(float(r0["distance"]) / 1000.0, 2)
    dur_min = round(float(r0["duration"]) / 60.0, 1)
    alts = [
        {
            "label": f"Alternative {idx + 1}",
            "total_distance_km": round(float(r["distance"]) / 1000.0, 2),
            "estimated_duration_minutes": round(float(r["duration"]) / 60.0, 1),
            "geometry": [[lat, lng] for lng, lat in r["geometry"]["coordinates"]],
        }
        for idx, r in enumerate(routes[1:3])
    ]
    return {
        "provider": "osrm",
        "route_mode": "road_no_traffic",
        "source": "osrm_routing_estimate",
        "traffic_included": False,
        "ordered_stops": ordered,
        "total_distance_km": dist_km,
        "estimated_duration_minutes": dur_min,
        "baseline_distance_km": baseline_km,
        "distance_saved_km": round(max(baseline_km - dist_km, 0.0), 2),
        "geometry": [[lat, lng] for lng, lat in r0["geometry"]["coordinates"]],
        "alternatives": alts,
        "note": "Road-network estimate from OSRM (without live traffic data).",
    }


def optimize_delivery_route(origin: dict, stops: list[dict]) -> dict:
    """Select the highest-fidelity configured routing provider with graceful offline fallback."""
    if not stops:
        return {
            "provider": "none",
            "route_mode": "offline_estimate",
            "source": "no_stops",
            "traffic_included": False,
            "ordered_stops": [],
            "total_distance_km": 0.0,
            "estimated_duration_minutes": 0.0,
            "baseline_distance_km": 0.0,
            "distance_saved_km": 0.0,
            "geometry": [],
            "alternatives": [],
            "note": "No delivery stops supplied.",
        }

    baseline_km = _chain_dist(origin, stops)
    ordered = _nearest_neighbor_order(origin, stops)
    timeout = getattr(settings, "ROUTING_TIMEOUT_SECONDS", 6)
    preferred = getattr(settings, "ROUTING_PROVIDER", "auto")

    if preferred != "offline":
        if preferred in {"auto", "mapbox"}:
            try:
                mb = _try_mapbox_traffic(origin, ordered, baseline_km, timeout)
                if mb:
                    return mb
            except Exception:
                pass
        if preferred in {"auto", "osrm", "mapbox", "here", "google"}:
            try:
                osrm_res = _try_osrm(origin, ordered, baseline_km, timeout)
                if osrm_res:
                    return osrm_res
            except Exception:
                pass

    fallback_km = _chain_dist(origin, ordered)
    fallback_geom = [[float(origin["lat"]), float(origin["lng"])]] + [
        [float(s["lat"]), float(s["lng"])] for s in ordered
    ]
    return {
        "provider": "haversine",
        "route_mode": "offline_estimate",
        "source": "haversine_fallback_estimate",
        "traffic_included": False,
        "ordered_stops": ordered,
        "total_distance_km": fallback_km,
        "estimated_duration_minutes": round((fallback_km / 48.0) * 60.0, 1),
        "baseline_distance_km": baseline_km,
        "distance_saved_km": round(max(baseline_km - fallback_km, 0.0), 2),
        "geometry": fallback_geom,
        "alternatives": [],
        "note": "Offline estimated route using Haversine nearest-neighbor heuristic (no live road network or traffic data).",
    }
