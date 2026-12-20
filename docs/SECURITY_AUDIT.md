# NEXUS — Security Audit Summary

## Controls Implemented & Verified
- **Authentication:** Custom UUID email user, PBKDF2 password hashing, Simple JWT access (`30m`) + rotating refresh (`7d`) + blacklist on logout, single-use SHA-256 hashed verification/reset tokens, auth rate throttling (`15/min`).
- **Authorization (RBAC):** Server-side DRF permissions across 7 roles / 26 permissions; public registration strictly locked to `customer`; escalation guards prevent Ops Admins from granting `super_admin`; Super Admin self-demotion blocked.
- **Data Isolation:** Customers can only read/cancel their own orders, support tickets, shipments, GPS location history, and notifications (`404`/`403` verified).
- **Public Tracking Privacy:** `/api/v1/shipments/track/{tracking_id}/` strips phone, street address, driver name, and email.
- **GPS Write Authorization:** Only the assigned delivery driver or Logistics/Ops/Super Admin may submit coordinates; invalid lat/lng rejected (`400`).
- **Ledger & Audit Integrity:** Both `AuditLog` and `InventoryTransaction` block updates & deletions at the model layer.
- **Server-Side INR Totals:** Order prices, GST, and line totals are computed strictly from `Product` DB records — tampered frontend prices are ignored.
- **Production Hardening (`config/settings/prod.py`):** Refuses weak secret keys, refuses SQLite, refuses `*` hosts, enforces HSTS, SSL redirect, `HttpOnly`/`Secure`/`SameSite=Lax` cookies, `X-Frame-Options: DENY`, `nosniff`, and disables DRF browsable API.

## Remaining Production Checklist / Risks
1. **External Secrets & TLS:** Provision strong `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`, SMTP credentials, and HTTPS certificate before going live.
2. **PostgreSQL & Redis:** Not installed on the local development workstation; must be provisioned and tested in staging before production cutover.
3. **Browser Token Storage:** Access/refresh JWTs currently use `sessionStorage`; migrating to `HttpOnly` cookie refresh tokens is recommended for high-security deployments.
4. **Live WebSocket & Load Testing:** Run end-to-end WebSocket reconnect and concurrent PostgreSQL row-locking stress tests against staging Redis + Postgres.
