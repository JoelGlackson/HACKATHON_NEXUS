from django.contrib import admin

from .models import Warehouse


@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "city", "state", "total_capacity_units", "is_active")
    list_filter = ("state", "is_active")
    search_fields = ("code", "name", "city")
