"""Root URL configuration for NEXUS."""
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

from .views import HealthCheckView

api_v1_patterns = [
    path("health/", HealthCheckView.as_view(), name="health-check"),
    path("auth/", include("accounts.urls")),
    path("", include("users.urls")),
    path("", include("audit.urls")),
    path("", include("customers.urls")),
    path("", include("products.urls")),
    path("", include("orders.urls")),
    path("", include("warehouses.urls")),
    path("", include("shipments.urls")),
    path("", include("inventory.urls")),
    path("", include("suppliers.urls")),
    path("", include("procurement.urls")),
    path("", include("ai_engine.urls")),
    path("", include("notifications.urls")),
    path("", include("analytics.urls")),
]

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include(api_v1_patterns)),
    # OpenAPI / Swagger Documentation
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]
