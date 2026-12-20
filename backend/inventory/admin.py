from django.contrib import admin

from .models import Inventory, InventoryTransaction


@admin.register(Inventory)
class InventoryAdmin(admin.ModelAdmin):
    list_display = ("product", "warehouse", "current_stock", "reserved_stock", "reorder_level", "updated_at")
    list_filter = ("warehouse",)
    search_fields = ("product__sku", "warehouse__code")


@admin.register(InventoryTransaction)
class InventoryTransactionAdmin(admin.ModelAdmin):
    list_display = ("created_at", "transaction_type", "product", "warehouse", "quantity", "reference_number")
    list_filter = ("transaction_type", "warehouse")
    readonly_fields = [f.name for f in InventoryTransaction._meta.fields]
