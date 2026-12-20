from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import PublicTrackingView, ShipmentViewSet

router = DefaultRouter()
router.register("shipments", ShipmentViewSet, basename="shipment")

urlpatterns = [
    path("shipments/track/<str:tracking_id>/", PublicTrackingView.as_view(), name="shipment-public-track"),
    path("", include(router.urls)),
]
