# NEXUS — Intelligent Supply Chain Management Platform

**Tagline:** *Connecting Every Link. Predicting Every Move.*

> **Hackathon Project:** THE DUNDER MIFFLIN SUPPLY CHAIN DISASTER  
> A shipment of paper has gone missing, suppliers are delaying deliveries, and customers are threatening to cancel orders. Michael has promised every shipment will be on time.

NEXUS is a full-stack intelligent supply chain management platform designed for paper distribution operations. It unifies customers, employees, administrators, suppliers, warehouses, orders, shipments, inventory, transportation, and AI-powered predictions.

## Current Status: Phase 1 Complete

Phase 1 delivers the secure foundation.

### Backend (`backend/`)
- Django 6.1
- Django REST Framework
- Simple JWT authentication
- drf-spectacular OpenAPI documentation
- Django Channels (ASGI)

**Implemented applications:**

- `accounts`: Custom UUID email-based User, single-use hashed ActionToken, JWT login/register/refresh/logout, profile, password management, forgot/reset password, email verification.
- `users`: Normalized RBAC (Permission, Role, UserRole, EmployeeProfile), seven core roles, multi-role support, escalation guards, role seeding and platform summary.
- `audit`: Immutable append-only AuditLog model, audit helper service and read-only admin API.

### Frontend (`frontend/`)
- React 19 + TypeScript + Vite
- Tailwind CSS
- React Router
- Axios with JWT refresh queue
- React Hook Form + Zod
- Framer Motion
- Lucide icons

**Implemented features:**
- Split-screen Login / Company Introduction page.
- Company overview, mission, vision and solutions.
- Animated SVG supply chain network.
- Login, registration and employee requests.
- Forgot/reset password and email verification.
- Role-aware application shell.
- Light/Dark theme toggle.
- Responsive mobile navigation.
- Admin dashboard.
- User and employee approvals.
- Roles and RBAC matrix.
- Immutable audit logs.
- Profile and security pages.

## Environment Notes

- **Database:** PostgreSQL is supported. SQLite is configured for local development when PostgreSQL is unavailable. Production requires PostgreSQL.
- **Realtime:** Redis Channel Layer when configured, with in-memory fallback for local development.
- **Email:** SMTP when configured, with Django console backend fallback.

## Quick Start

### 1. Backend

```powershell
cd backend
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_roles
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

### 2. Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`.

### 3. API Documentation

Once the backend is running:

- Swagger UI: `http://127.0.0.1:8000/api/docs/`
- ReDoc: `http://127.0.0.1:8000/api/redoc/`
- Health Check: `http://127.0.0.1:8000/api/v1/health/`

### 4. Tests and Typecheck

Backend:

```powershell
cd backend
.\.venv\Scripts\python.exe manage.py test accounts users audit
```

Frontend:

```powershell
cd frontend
npm run typecheck
npm run build
```

## Local Demo Accounts (Development Only)

Demo accounts are seeded using `manage.py seed_demo`. The command refuses to run when `DEBUG=False`.

Default development password: `NexusDemo!2026`

| Role | Email |
|---|---|
| Super Admin | `admin@nexus-demo.local` |
| Operations Admin | `ops@nexus-demo.local` |
| Warehouse Manager | `warehouse@nexus-demo.local` |
| Logistics Manager | `logistics@nexus-demo.local` |
| Procurement Manager | `procurement@nexus-demo.local` |
| Employee + Customer | `employee@nexus-demo.local` |
| Customer | `customer@nexus-demo.local` |

**Security:** Demo credentials are for local development only. Never use them in production.

## Project Roadmap

NEXUS is being developed in phases, progressively expanding its supply chain management, analytics, automation and AI-powered decision-making capabilities.

