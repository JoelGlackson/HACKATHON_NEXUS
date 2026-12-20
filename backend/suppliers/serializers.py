from rest_framework import serializers

from config.localization import format_date_ist, format_indian_phone, normalize_indian_phone

from .models import Supplier, SupplierDelivery
from .scorecard import compute_supplier_scorecard


class SupplierDeliverySerializer(serializers.ModelSerializer):
    expected_delivery_display = serializers.SerializerMethodField()
    actual_delivery_display = serializers.SerializerMethodField()

    class Meta:
        model = SupplierDelivery
        fields = [
            "id",
            "supplier",
            "purchase_order_ref",
            "expected_delivery_date",
            "expected_delivery_display",
            "actual_delivery_date",
            "actual_delivery_display",
            "ordered_quantity",
            "received_quantity",
            "accepted_quantity",
            "rejected_quantity",
            "delay_days",
            "status",
            "quality_notes",
            "created_at",
        ]
        read_only_fields = ["id", "delay_days", "status", "created_at"]

    def get_expected_delivery_display(self, obj) -> str:
        return format_date_ist(obj.expected_delivery_date)

    def get_actual_delivery_display(self, obj) -> str:
        return format_date_ist(obj.actual_delivery_date)

    def validate(self, attrs):
        received = attrs.get("received_quantity", 0)
        accepted = attrs.get("accepted_quantity", 0)
        rejected = attrs.get("rejected_quantity", 0)
        if accepted + rejected > received:
            raise serializers.ValidationError("Accepted + rejected quantity cannot exceed received quantity.")
        return attrs


class SupplierSerializer(serializers.ModelSerializer):
    phone_display = serializers.SerializerMethodField()
    formatted_address = serializers.CharField(read_only=True)
    reliability_score = serializers.SerializerMethodField()
    rating_band = serializers.SerializerMethodField()

    class Meta:
        model = Supplier
        fields = [
            "id",
            "supplier_code",
            "name",
            "contact_person",
            "phone",
            "phone_display",
            "email",
            "gst_number",
            "category",
            "address_line1",
            "address_line2",
            "locality",
            "city",
            "district",
            "state",
            "pin_code",
            "country",
            "formatted_address",
            "is_active",
            "is_demo_supplier",
            "notes",
            "reliability_score",
            "rating_band",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def get_phone_display(self, obj) -> str:
        return format_indian_phone(obj.phone)

    def get_reliability_score(self, obj) -> float | None:
        return compute_supplier_scorecard(obj)["overall_reliability_score"]

    def get_rating_band(self, obj) -> str:
        return compute_supplier_scorecard(obj)["rating_band"]

    def validate_phone(self, value: str) -> str:
        return normalize_indian_phone(value)
