# NEXUS — GPS Tracking Integration Guide

NEXUS supports real GPS ingestion from an **Android driver app**, **vehicle telematics device**, or **third-party GPS provider API** through `backend/shipments/gps.py`.

## Authenticated Location Update Endpoint
`POST /api/v1/shipments/{id}/gps-update/`

Authorized callers: **assigned delivery employee**, **Logistics Manager**, **Operations Admin**, or **Super Admin** only.

```json
{
  "latitude": 12.715000,
  "longitude": 77.281000,
  "speed_kmh": 54.0,
  "heading": 220.0,
  "accuracy_m": 8.5,
  "location_name": "Ramanagara NH-275",
  "source": "android_app"
}
```

Valid sources: `gps_device`, `android_app`, `provider_api`, `simulated`.  
Stale GPS threshold is controlled by `GPS_STALE_MINUTES` (default `15`).

## Location History Endpoint
`GET /api/v1/shipments/{id}/location-history/` *(customer-isolated; returns up to 200 latest breadcrumbs)*

## Development Simulator (Labeled DEMO DATA)
```powershell
python scripts/simulate_gps.py --shipment-id <UUID> --token <JWT_ACCESS_TOKEN>
```
