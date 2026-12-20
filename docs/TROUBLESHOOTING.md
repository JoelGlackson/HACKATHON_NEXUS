# NEXUS — Troubleshooting Guide

- **Search icon overlapping input text:** Fixed globally by moving `.nexus-input` into `@layer components` in `frontend/src/index.css`. Hard-refresh browser (`Ctrl+Shift+R`) if cached.
- **Port 8000 / 5173 already in use:** Stop the old terminal process or pass another port (`runserver 127.0.0.1:8001`).
- **`ImproperlyConfigured: PostgreSQL is required`:** Expected when `DJANGO_ENV=prod` with `DB_ENGINE=sqlite`. Use `DJANGO_ENV=dev` locally or configure PostgreSQL.
- **No emails arriving:** Leave `EMAIL_HOST` blank in dev to inspect rendered messages in the Django console, or configure SMTP TLS/SSL credentials in `.env`.
- **Map route says "Offline Estimated Route":** Public OSRM may be rate-limited or offline; the Haversine fallback keeps route optimization usable. Set `MAPBOX_ACCESS_TOKEN` for live traffic routing.
- **GPS says "GPS Stale / Awaiting Ping":** No coordinate update arrived within `GPS_STALE_MINUTES` (default 15). Push a fix via `POST /api/v1/shipments/{id}/gps-update/` or run `scripts/simulate_gps.py`.
