# NEXUS — Traffic-Aware Routing Configuration

`backend/ai_engine/routing_service.py` supports three honestly labeled routing modes:

| Mode | Provider | Live Traffic? | Config Env Var |
| --- | --- | --- | --- |
| `live_traffic` | **Mapbox Directions (`driving-traffic`)** | **Yes** | `MAPBOX_ACCESS_TOKEN` |
| `road_no_traffic` | **OSRM** (`router.project-osrm.org`) | **No** | `OSRM_BASE_URL` |
| `offline_estimate` | **Haversine Nearest-Neighbor** | **No** | Automatic fallback |

Placeholders for `HERE_API_KEY` and `GOOGLE_MAPS_API_KEY` are also wired into `.env.example` and `/api/v1/health/`.  
All distances use **kilometres (km)** and durations use **minutes**.  
The UI explicitly labels every route with its exact `route_mode` badge so offline estimates are never disguised as live traffic.
