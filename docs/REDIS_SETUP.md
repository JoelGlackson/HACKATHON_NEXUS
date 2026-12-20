# NEXUS — Redis, Channels & Celery Setup

Redis powers:
- **Django Channels** WebSocket fan-out across workers (`REDIS_URL`, DB `/0`)
- **Celery** task broker (`CELERY_BROKER_URL`, DB `/1`) and result backend (`CELERY_RESULT_BACKEND`, DB `/2`)

## Start Redis
- **Docker:** `docker compose up -d redis`
- **Windows:** Use Memurai or WSL2 Redis (`sudo service redis-server start`)

## Start ASGI Server & Celery Worker
```powershell
cd backend
# WebSocket + HTTP ASGI Server
.\.venv\Scripts\daphne.exe -b 0.0.0.0 -p 8000 config.asgi:application

# Celery Worker (optional background emails)
.\.venv\Scripts\celery.exe -A config worker -l info
```

Verify Redis connectivity via `GET /api/v1/health/` → check the `redis` block.
