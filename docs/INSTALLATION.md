# NEXUS — Installation Guide (Windows)

## Prerequisites
- **Python 3.12+** (currently verified on Python 3.15.2)
- **Node.js 20+** and **npm** (verified on Node v26.15.0 / npm 11.21.3)
- **Git**
- **PostgreSQL 16+** *(required for production; optional for local SQLite dev fallback)*
- **Redis 7+** *(required for production Channels WebSockets & Celery workers)*

## Steps
```powershell
git clone <your-repo-url> NEXUS
cd NEXUS
Copy-Item .env.example .env

# Backend setup
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_nexus_demo

# Frontend setup
cd ..\frontend
npm ci
```
