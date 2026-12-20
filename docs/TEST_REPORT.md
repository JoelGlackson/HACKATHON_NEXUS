# NEXUS — Test Execution Report

**Execution Date:** 2026-12-20 (IST)  
**Test Database:** Isolated in-memory SQLite test DB created and destroyed automatically by Django's test runner (`manage.py test`).

## Summary
- **Backend & End-to-End Integration Suite:** **28 / 28 PASSED** (`22.161s`)
- **Django System Check:** **0 issues**
- **Frontend TypeScript Check (`tsc --noEmit`):** **0 errors**
- **Frontend Production Build (`vite build`):** **PASSED** (`8.65s`, 2,765 modules transformed)

## Executed Suites
| Test Suite / Workflow | Result | Coverage |
| --- | --- | --- |
| `accounts.tests` | **PASSED (5/5)** | Public registration escalation guard, single-use & expired action tokens, login/refresh/logout blacklist, password reset |
| `users.tests` | **PASSED (5/5)** | Customer RBAC block, Ops Admin escalation guard, dual Customer+Employee role assignment, self-demotion guard, real DB platform summary |
| `audit.tests` | **PASSED (2/2)** | Model-level `AuditLog` immutability, read-only admin API |
| `orders.tests` | **PASSED (6/6)** | India `+91` phone, 6-digit PIN, INR grouping, server-side GST totals, customer isolation, lifecycle validation, support tickets |
| `shipments.tests` | **PASSED (1/1)** | Shipment creation, delay reporting, delivery confirmation, public non-PII tracking |
| `inventory.tests` | **PASSED (1/1)** | Raw material stock-in, negative-stock guard, atomic warehouse transfer, ledger immutability |
| `procurement.tests` | **PASSED (1/1)** | Unrated insufficient-data scorecard, PO approve, over-receive block, partial receive into inventory, weighted score calculation |
| `ai_engine.tests` | **PASSED (1/1)** | AI Control Tower auth, forecast sufficiency, analytics INR overview, CSV export, ReportLab `%PDF` export, offline Haversine fallback |
| `tests_integration.py` | **PASSED (6/6)** | Workflow A (Order→Shipment→GPS→Delivery), Workflow B & E (Raw Material Consumption→Sklearn Forecast→PO Receive), Notification isolation, mocked Mapbox `live_traffic` + alternatives, SMTP HTML/text templates + deduplication, extended `/health/` |

## Not Executed in This Sandbox
- **Live PostgreSQL 16 & Redis 7 runtime tests:** Not installed on this workstation.
- **Playwright / headless browser E2E against live loopback ports:** Loopback binding is blocked inside this terminal sandbox; verify manually in a standard shell with `runserver` + `npm run dev`.
- **Live paid external API calls (Mapbox, HERE, Google, SMTP provider, physical GPS hardware):** Intentionally not called during automated tests.
