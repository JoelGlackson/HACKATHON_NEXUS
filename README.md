# NEXUS — Intelligent Supply Chain Management Platform

**Tagline:** *Connecting Every Link. Predicting Every Move.*  
**Challenge:** EXCEPTIONS 2026 — Path 4: The Dunder Mifflin Supply Chain Disaster  
**Localization:** **India** (`+91` E.164 mobile validation, INR `₹` formatting with GST, 6-digit PIN codes, Indian cities/states, `Asia/Kolkata` IST timezone, `DD-MM-YYYY` dates)  
**SDGs:** SDG 9 (Industry, Innovation & Infrastructure) · SDG 12 (Responsible Consumption & Production) · SDG 13 (Climate Action)

---

## Implemented Modules (All Checkpoints 1–4 + Full Stack)

1. **Identity, RBAC & Immutable Audit (`accounts`, `users`, `audit`)**
   - UUID email-based authentication, Simple JWT with refresh token rotation & logout blacklisting
   - 7 roles (`super_admin`, `operations_admin`, `warehouse_manager`, `logistics_manager`, `procurement_manager`, `employee`, `customer`), 26 granular permissions, dual-role support (e.g. `KIRAN`: Customer + Employee)
   - Immutable append-only `AuditLog`
2. **Customers, Products & Orders (`customers`, `products`, `orders`)**
   - Indian address mixin, `+91` phone & PIN validation, Support Tickets
   - INR Product Catalogue with GST rates & server-side decimal total calculations
   - Validated order lifecycle (`pending → confirmed → processing → packed → dispatched → delivered` + `cancelled`) with customer data isolation & order timeline
3. **Checkpoint 1 — Shipment Tracker & Logistics (`warehouses`, `shipments`)**
   - Unique `NXS-YYYYMMDD-XXXXXX` tracking IDs, delivery assignment, delay reporting, delivery confirmation (syncs related order!)
   - Interactive **React Leaflet + OpenStreetMap** map across Indian corridors (clearly marked **Simulated Demo Tracking**)
   - Public safe non-PII tracking endpoint (`/api/v1/shipments/track/{tracking_id}/`)
   - Django Channels WebSocket consumer (`ws/shipments/<tracking_id>/`) with JWT authorization
4. **Checkpoint 2 — Inventory Management & AI Predictor (`inventory`, `ai_engine`)**
   - Multi-warehouse stock tracking with atomic row-locked transactions (`stock_in`, `stock_out`, `transfer_in`, `transfer_out`, `adjustment`, `damaged`, `reserved`, `released`)
   - Immutable `InventoryTransaction` ledger & negative-stock protection
   - **Pandas + NumPy + Scikit-learn** (`LinearRegression`) demand forecasting with honest `data_sufficiency` flags
5. **Checkpoint 3 — Supplier Scorecard & Procurement (`suppliers`, `procurement`)**
   - Indian supplier directory, historical delivery logs, transparent weighted scorecard (`35% On-Time · 30% Quality · 25% Completion · 10% Delay`)
   - Purchase Order lifecycle (`draft → submitted → approved → ordered → partially_received → received / cancelled`)
   - Partial/full goods receiving atomically updates inventory & records supplier delivery history
6. **Checkpoint 4 — Smart Warehouses, Routing & AI Control Tower (`ai_engine`, `warehouses`)**
   - Multi-warehouse capacity bars & interactive India hub map
   - Multi-stop route optimizer via **OSRM** (`router.project-osrm.org`) with transparent offline **Haversine nearest-neighbor fallback** (metric km/mins, clearly noting no live traffic)
   - Shipment delay risk predictor (**Scikit-learn `RandomForestClassifier`** when sufficient labeled history exists, honest rule-based fallback otherwise)
   - Unified **NEXUS AI Control Tower** combining alerts & explainable recommendations
7. **Notifications, Analytics & Reports (`notifications`, `analytics`)**
   - In-app notification centre with live unread count badge, mark read, mark all read
   - Live Recharts dashboards (INR revenue trends, inventory health pie, shipment status bars)
   - Authenticated **CSV** and **ReportLab PDF** report downloads (`orders`, `shipments`, `inventory`, `suppliers`, `purchase-orders`)

---

## Startup Commands

### Backend (`D:\@Glackson\NEXUS\backend`)
```powershell
cd D:\@Glackson\NEXUS\backend
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_nexus_demo   # DEV ONLY (DEBUG=True)
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

- **Swagger UI:** `http://127.0.0.1:8000/api/docs/`
- **ReDoc:** `http://127.0.0.1:8000/api/redoc/`
- **Health Check:** `http://127.0.0.1:8000/api/v1/health/`

### Frontend (`D:\@Glackson\NEXUS\frontend`)
```powershell
cd D:\@Glackson\NEXUS\frontend
npm run dev
```
Open `http://127.0.0.1:5173`.

### Running Tests & Verification
```powershell
# Backend tests (all apps)
cd D:\@Glackson\NEXUS\backend
.\.venv\Scripts\python.exe manage.py test

# Frontend typecheck & production build
cd D:\@Glackson\NEXUS\frontend
npm run typecheck
npm run build
```

---

## Labeled Indian Demo Accounts (DEV ONLY)

Seeded by `manage.py seed_nexus_demo` (refuses when `DEBUG=False`).  
Default local dev password: **`NexusDemo!2026`** (override via `NEXUS_DEMO_PASSWORD`).

| Display Name | Email | Role(s) |
| --- | --- | --- |
| **JOEL Glackson** | `admin@nexus-demo.local` | Super Admin |
| **USHA** | `ops@nexus-demo.local` | Operations Admin |
| **MANASA** | `warehouse@nexus-demo.local` | Warehouse Manager |
| **HARISH** | `logistics@nexus-demo.local` | Logistics Manager |
| **ARJUN** | `procurement@nexus-demo.local` | Procurement Manager |
| **PRIYA** | `employee@nexus-demo.local` | Employee |
| **RAHUL** | `rahul@nexus-demo.local` | Customer |
| **ANANYA** | `ananya@nexus-demo.local` | Customer |
| **KIRAN** | `kiran@nexus-demo.local` | Customer + Employee (Dual Role) |

---

## Environment & Deployment Notes

- **Database**: Production (`DJANGO_ENV=prod`) strictly requires **PostgreSQL** (`DB_ENGINE=postgresql`). Local dev currently uses `DB_ENGINE=sqlite` in the gitignored `.env` because PostgreSQL is not installed on this workstation.
- **Realtime**: Set `REDIS_URL` and `ENABLE_CHANNEL_BROADCASTS=True` and run via Daphne (`daphne -b 0.0.0.0 -p 8000 config.asgi:application`) for multi-worker WebSocket broadcasts.
- **Docker Compose**: See `docs/docker-compose.example.yml` for provisioning PostgreSQL 16 + Redis 7.
