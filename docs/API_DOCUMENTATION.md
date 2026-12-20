# NEXUS — API Documentation

- **Swagger UI:** `/api/docs/`
- **ReDoc:** `/api/redoc/`
- **Raw OpenAPI 3.0 Schema:** `/api/schema/` (exported snapshot: [openapi-full.yaml](file:///D:/@Glackson/NEXUS/docs/openapi-full.yaml))

## Key Versioned Endpoints (`/api/v1/`)
- **System:** `GET /health/`
- **Auth:** `POST /auth/register/`, `POST /auth/login/`, `POST /auth/token/refresh/`, `POST /auth/logout/`, `GET|PATCH /auth/profile/`, `POST /auth/change-password/`, `POST /auth/forgot-password/`, `POST /auth/reset-password/`, `POST /auth/verify-email/`
- **RBAC & Audit:** `/users/`, `/users/{id}/roles/`, `/roles/`, `/permissions/`, `/platform/summary/`, `/audit-logs/`
- **Customers & Orders:** `/customers/`, `/customers/me/`, `/support-tickets/`, `/products/`, `/product-categories/`, `/orders/`, `/orders/{id}/status/`, `/orders/{id}/cancel/`, `/orders/{id}/timeline/`
- **Shipments & GPS:** `/shipments/`, `/shipments/{id}/assign/`, `/shipments/{id}/events/`, `/shipments/{id}/gps-update/`, `/shipments/{id}/location-history/`, `/shipments/{id}/report-delay/`, `/shipments/{id}/confirm-delivery/`, `GET /shipments/track/{tracking_id}/`
- **Raw Material Inventory:** `/inventory/`, `/inventory/transactions/`, `/inventory/stock-in/`, `/inventory/stock-out/`, `/inventory/transfer/`, `/inventory/adjustment/`, `/inventory/alerts/`, `/inventory/warehouse-summary/`
- **Suppliers & Procurement:** `/suppliers/`, `/suppliers/{id}/scorecard/`, `/suppliers/compare/`, `/suppliers/{id}/deliveries/`, `/purchase-orders/`, `/purchase-orders/{id}/approve/`, `/purchase-orders/{id}/receive/`, `/purchase-orders/{id}/cancel/`
- **AI Engine:** `/ai/inventory-forecast/`, `/ai/delay-prediction/`, `/ai/delay-predictions/`, `/ai/route-optimization/`, `/ai/supplier-insights/`, `/ai/control-tower/`
- **Notifications & Analytics:** `/notifications/`, `/notifications/{id}/read/`, `/notifications/mark-all-read/`, `/notifications/unread-count/`, `/analytics/overview/`, `/analytics/orders/`, `/analytics/shipments/`, `/analytics/inventory/`, `/analytics/suppliers/`, `/analytics/warehouses/`, `/analytics/logistics/`, `/analytics/reports/{type}/?format=csv|pdf`
