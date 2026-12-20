from django.urls import path

from .views import (
    ControlTowerView,
    DelayPredictionListView,
    DelayPredictionView,
    InventoryForecastView,
    RouteOptimizationView,
    SupplierInsightsView,
)

urlpatterns = [
    path("ai/inventory-forecast/", InventoryForecastView.as_view(), name="ai-inventory-forecast"),
    path("ai/delay-prediction/", DelayPredictionView.as_view(), name="ai-delay-prediction"),
    path("ai/delay-predictions/", DelayPredictionListView.as_view(), name="ai-delay-predictions"),
    path("ai/route-optimization/", RouteOptimizationView.as_view(), name="ai-route-optimization"),
    path("ai/supplier-insights/", SupplierInsightsView.as_view(), name="ai-supplier-insights"),
    path("ai/control-tower/", ControlTowerView.as_view(), name="ai-control-tower"),
]
