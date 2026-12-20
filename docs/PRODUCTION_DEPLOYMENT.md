# NEXUS — Production Deployment Guide

## Architecture
`Internet (HTTPS) -> Reverse Proxy / TLS -> Nginx (Frontend SPA + /api & /ws proxy) -> Daphne ASGI (Django + Channels) + Celery Worker -> Internal PostgreSQL 16 + Internal Redis 7`

Neither PostgreSQL (`5432`) nor Redis (`6379`) ports are published in `docker-compose.yml`.

## Steps
1. Copy `.env.example` to `.env` and fill in strong production values:
   - `DJANGO_ENV=prod`, `DJANGO_DEBUG=False`, 50+ char `DJANGO_SECRET_KEY`
   - Explicit `DJANGO_ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`
   - `DB_ENGINE=postgresql`, `POSTGRES_*`
   - `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`
   - `EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`
   - Optional: `MAPBOX_ACCESS_TOKEN` (live traffic routing), `LIVE_GPS_API_URL`
2. Build and launch stack:
   ```powershell
   docker compose up -d --build
   docker compose exec backend python manage.py migrate
   docker compose exec backend python manage.py seed_roles
   docker compose exec backend python manage.py check --deploy
   ```
3. **Never** run `seed_demo` / `seed_nexus_demo` / `seed_raw_materials` in production (they refuse when `DEBUG=False`).
4. Terminate HTTPS at your load balancer / Caddy / Certbot Nginx layer.
