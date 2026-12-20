from rest_framework import serializers

from config.localization import format_indian_phone, normalize_indian_phone

from .models import Warehouse


class WarehouseSerializer(serializers.ModelSerializer):
    manager_name = serializers.CharField(source="manager.full_name", read_only=True, default="")
    formatted_address = serializers.CharField(read_only=True)
    contact_phone_display = serializers.SerializerMethodField()
    used_capacity_units = serializers.SerializerMethodField()
    capacity_utilization_pct = serializers.SerializerMethodField()
    products_stored_count = serializers.SerializerMethodField()

    class Meta:
        model = Warehouse
        fields = [
            "id",
            "code",
            "name",
            "contact_phone",
            "contact_phone_display",
            "address_line1",
            "address_line2",
            "locality",
            "city",
            "district",
            "state",
            "pin_code",
            "country",
            "formatted_address",
            "latitude",
            "longitude",
            "manager",
            "manager_name",
            "total_capacity_units",
            "used_capacity_units",
            "capacity_utilization_pct",
            "products_stored_count",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def get_contact_phone_display(self, obj: Warehouse) -> str:
        return format_indian_phone(obj.contact_phone)

    def get_used_capacity_units(self, obj: Warehouse) -> int:
        return obj.get_used_units()

    def get_capacity_utilization_pct(self, obj: Warehouse) -> float | None:
        return obj.get_utilization_pct()

    def get_products_stored_count(self, obj: Warehouse) -> int:
        if hasattr(obj, "inventory_items"):
            return obj.inventory_items.count()
        return 0

    def validate_contact_phone(self, value: str) -> str:
        return normalize_indian_phone(value)
