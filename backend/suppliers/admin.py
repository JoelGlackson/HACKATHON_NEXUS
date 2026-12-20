from django.contrib import admin

from .models import Supplier, SupplierDelivery


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ("supplier_code", "name", "city", "state", "category", "is_active")
    list_filter = ("state", "category", "is_active")
    search_fields = ("supplier_code", "name", "city")


@admin.register(SupplierDelivery)
class SupplierDeliveryAdmin(admin.ModelAdmin):
    list_display = ("supplier", "purchase_order_ref", "expected_delivery_date", "actual_delivery_date", "delay_days", "status")
    list_filter = ("status",)
