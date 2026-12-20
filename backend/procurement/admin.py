from django.contrib import admin

from .models import PurchaseOrder, PurchaseOrderItem


class POItemInline(admin.TabularInline):
    model = PurchaseOrderItem
    extra = 0


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ("po_number", "supplier", "destination_warehouse", "status", "total_inr", "expected_delivery_date")
    list_filter = ("status",)
    search_fields = ("po_number", "supplier__name")
    inlines = [POItemInline]
