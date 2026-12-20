from django.contrib import admin

from .models import Shipment, ShipmentEvent


class ShipmentEventInline(admin.TabularInline):
    model = ShipmentEvent
    extra = 0
    readonly_fields = ("created_at",)


@admin.register(Shipment)
class ShipmentAdmin(admin.ModelAdmin):
    list_display = ("tracking_id", "origin_warehouse", "city", "status", "priority", "is_simulated_tracking")
    list_filter = ("status", "priority", "is_simulated_tracking", "state")
    search_fields = ("tracking_id", "city", "vehicle_number")
    inlines = [ShipmentEventInline]
