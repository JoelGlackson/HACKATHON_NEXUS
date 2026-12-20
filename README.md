# NEXUS — Intelligent Supply Chain Management Platform

**Tagline:** *Connecting Every Link. Predicting Every Move.*

NEXUS is a full-stack intelligent supply chain management platform designed for paper distribution operations — unifying customers, employees, administrators, suppliers, warehouses, orders, shipments, inventory, transportation, and AI-powered predictions.

## Current Status: Phase 1 Complete

Phase 1 delivers the secure foundation:
- **Backend (`backend/`)**: Django 6.1 + Django REST Framework + Simple JWT + drf-spectacular OpenAPI + Django Channels (ASGI).
- **Apps Implemented**:
  - `accounts`: Custom UUID email-based `User`, single-use hashed `ActionToken`, JWT login/register/refresh/logout, profile, change password, forgot/reset password, email verification, resend verification.
  - `users`: Normalized RBAC (`Permission`, `Role`, `UserRole`, `EmployeeProfile`), 7 core roles, multi-role support (e.g., Customer + Employee), escalation guards, `seed_roles` command, `/platform/summary/`.
  - `audit`: Immutable append-only `AuditLog` model, audit helper service, read-only admin API.
- **Frontend (`frontend/`)**: React 19 + TypeScript + Vite + Tailwind CSS + React Router + Axios (with JWT refresh queue) + React Hook Form + Zod + Framer Motion + Lucide icons.
  - Split-screen **Login / Company Introduction** page (*Who We Are*, *Mission*, *Vision*, *Our Solutions*, *Tech Highlights*, animated SVG supply chain network).
  - Full authentication flows (Login, Register with optional Employee request, Forgot/Reset Password, Email Verification).
  - Collapsible role-aware App Shell with Light/Dark theme toggle, breadcrumbs, responsive mobile drawer.
  - Live database-backed Admin Dashboard, Users & Employee Approvals, Roles & RBAC Matrix, Immutable Audit Logs, and Profile & Security pages.

## Environment Notes

- **Database**: Configured for **PostgreSQL** (`DB_ENGINE=postgresql`). Because PostgreSQL is not installed on the current local machine, `.env` defaults locally to `DB_ENGINE=sqlite` so development and tests run cleanly. Set `DB_ENGINE=postgresql` and supply `POSTGRES_*` variables in `.env` when PostgreSQL is provisioned. Production settings (`config.settings.prod`) strictly require PostgreSQL.
- **Realtime**: Uses `RedisChannelLayer` when `REDIS_URL` is configured, falling back to `InMemoryChannelLayer` in local dev.
- **Email**: Uses SMTP when `EMAIL_HOST` is configured, falling back to Django's console backend in local dev.

## Quick Start

### 1. Backend
```powershell
cd D:\@Glackson\NEXUS\backend
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_roles
.\.venv\Scripts\python.exe manage.py seed_demo   # DEV ONLY (DEBUG=True)
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

API docs once running:
- Swagger UI: `http://127.0.0.1:8000/api/docs/`
- ReDoc: `http://127.0.0.1:8000/api/redoc/`
- Health Check: `http://127.0.0.1:8000/api/v1/health/`

### 2. Frontend
```powershell
cd D:\@Glackson\NEXUS\frontend
npm run dev
```
Open `http://127.0.0.1:5173`.

### 3. Tests & Typecheck
```powershell
# Backend tests
cd D:\@Glackson\NEXUS\backend
.\.venv\Scripts\python.exe manage.py test accounts users audit

# Frontend typecheck & production build
cd D:\@Glackson\NEXUS\frontend
npm run typecheck
npm run build
```

## Clearly Labeled Local Demo Accounts (Dev Only)

Seeded via `manage.py seed_demo` (refuses to run when `DEBUG=False`). Default dev password: `NexusDemo!2026` (override via `--password` or `NEXUS_DEMO_PASSWORD`).

| Role | Email |
| --- | --- |
| Super Admin | `admin@nexus-demo.local` |
| Operations Admin | `ops@nexus-demo.local` |
| Warehouse Manager | `warehouse@nexus-demo.local` |
| Logistics Manager | `logistics@nexus-demo.local` |
| Procurement Manager | `procurement@nexus-demo.local` |
| Employee + Customer (Dual Role) | `employee@nexus-demo.local` |
| Customer | `customer@nexus-demo.local` |
