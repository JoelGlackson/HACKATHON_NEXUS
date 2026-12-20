# NEXUS — Local Development Guide

```powershell
# Terminal 1 — Django Backend
cd D:\@Glackson\NEXUS\backend
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000

# Terminal 2 — React Vite Frontend
cd D:\@Glackson\NEXUS\frontend
npm run dev
```

- **UI:** `http://127.0.0.1:5173`
- **API Health:** `http://127.0.0.1:8000/api/v1/health/`
- **Swagger UI:** `http://127.0.0.1:8000/api/docs/`
- **ReDoc:** `http://127.0.0.1:8000/api/redoc/`

Dev-only demo password (when `DEBUG=True`): `NexusDemo!2026` (override via `NEXUS_DEMO_PASSWORD`).
