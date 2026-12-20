from django.urls import path

from .views import (
    AnalyticsOverviewView,
    ExportReportView,
    InventoryAnalyticsView,
    LogisticsAnalyticsView,
    OrderAnalyticsView,
    ShipmentAnalyticsView,
    SupplierAnalyticsView,
    WarehouseAnalyticsView,
)

urlpatterns = [
    path("analytics/overview/", AnalyticsOverviewView.as_view(), name="analytics-overview"),
    path("analytics/orders/", OrderAnalyticsView.as_view(), name="analytics-orders"),
    path("analytics/shipments/", ShipmentAnalyticsView.as_view(), name="analytics-shipments"),
    path("analytics/inventory/", InventoryAnalyticsView.as_view(), name="analytics-inventory"),
    path("analytics/suppliers/", SupplierAnalyticsView.as_view(), name="analytics-suppliers"),
    path("analytics/warehouses/", WarehouseAnalyticsView.as_view(), name="analytics-warehouses"),
    path("analytics/logistics/", LogisticsAnalyticsView.as_view(), name="analytics-logistics"),
    path("analytics/reports/<str:report_type>/", ExportReportView.as_view(), name="analytics-export"),
]
