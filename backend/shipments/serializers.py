from rest_framework import serializers

from config.localization import (
    format_date_ist,
    format_datetime_ist,
    format_indian_phone,
    normalize_indian_phone,
)

from .gps import is_timestamp_stale
from .models import Shipment, ShipmentEvent, ShipmentLocationLog


class ShipmentLocationLogSerializer(serializers.ModelSerializer):
    recorded_at_display = serializers.SerializerMethodField()

    class Meta:
        model = ShipmentLocationLog
        fields = [
            "id",
            "latitude",
            "longitude",
            "speed_kmh",
            "heading",
            "accuracy_m",
            "location_name",
            "source",
            "recorded_at",
            "recorded_at_display",
        ]
        read_only_fields = ["id", "recorded_at_display"]

    def get_recorded_at_display(self, obj) -> str:
        return format_datetime_ist(obj.recorded_at)


class GPSUpdateSerializer(serializers.Serializer):
    latitude = serializers.DecimalField(max_digits=9, decimal_places=6)
    longitude = serializers.DecimalField(max_digits=9, decimal_places=6)
    speed_kmh = serializers.DecimalField(max_digits=6, decimal_places=2, required=False, allow_null=True)
    heading = serializers.DecimalField(max_digits=6, decimal_places=2, required=False, allow_null=True)
    accuracy_m = serializers.DecimalField(max_digits=7, decimal_places=2, required=False, allow_null=True)
    location_name = serializers.CharField(required=False, allow_blank=True, default="")
    source = serializers.ChoiceField(
        choices=ShipmentLocationLog.Source.choices,
        default=ShipmentLocationLog.Source.GPS_DEVICE,
    )
    recorded_at = serializers.DateTimeField(required=False)


class ShipmentEventSerializer(serializers.ModelSerializer):
    updated_by_name = serializers.CharField(source="updated_by.full_name", read_only=True, default="System")
    timestamp_display = serializers.SerializerMethodField()

    class Meta:
        model = ShipmentEvent
        fields = [
            "id",
            "previous_status",
            "new_status",
            "location",
            "latitude",
            "longitude",
            "description",
            "updated_by",
            "updated_by_name",
            "created_at",
            "timestamp_display",
        ]
        read_only_fields = ["id", "updated_by", "created_at"]

    def get_timestamp_display(self, obj) -> str:
        return format_datetime_ist(obj.created_at)


class ShipmentSerializer(serializers.ModelSerializer):
    order_number = serializers.CharField(source="order.order_number", read_only=True, default="")
    customer_code = serializers.CharField(source="customer.customer_code", read_only=True)
    customer_name = serializers.CharField(source="customer.user.full_name", read_only=True)
    origin_warehouse_code = serializers.CharField(source="origin_warehouse.code", read_only=True)
    origin_warehouse_name = serializers.CharField(source="origin_warehouse.name", read_only=True)
    origin_city = serializers.CharField(source="origin_warehouse.city", read_only=True)
    assigned_to_name = serializers.CharField(source="assigned_to.full_name", read_only=True, default="")
    formatted_address = serializers.CharField(read_only=True)
    contact_phone_display = serializers.SerializerMethodField()
    expected_delivery_display = serializers.SerializerMethodField()
    actual_delivery_display = serializers.SerializerMethodField()
    dispatched_at_display = serializers.SerializerMethodField()
    last_location_display = serializers.SerializerMethodField()
    is_location_stale = serializers.SerializerMethodField()
    events = ShipmentEventSerializer(many=True, read_only=True)

    class Meta:
        model = Shipment
        fields = [
            "id",
            "tracking_id",
            "order",
            "order_number",
            "customer",
            "customer_code",
            "customer_name",
            "origin_warehouse",
            "origin_warehouse_code",
            "origin_warehouse_name",
            "origin_city",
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
            "origin_lat",
            "origin_lng",
            "dest_lat",
            "dest_lng",
            "current_location_name",
            "current_lat",
            "current_lng",
            "last_location_at",
            "last_location_display",
            "is_location_stale",
            "tracking_interval_seconds",
            "is_simulated_tracking",
            "estimated_distance_km",
            "assigned_to",
            "assigned_to_name",
            "vehicle_number",
            "priority",
            "status",
            "dispatched_at",
            "dispatched_at_display",
            "expected_delivery_date",
            "expected_delivery_display",
            "actual_delivery_date",
            "actual_delivery_display",
            "delay_reason",
            "delivery_notes",
            "events",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "tracking_id",
            "dispatched_at",
            "actual_delivery_date",
            "created_at",
            "updated_at",
        ]

    def get_contact_phone_display(self, obj) -> str:
        return format_indian_phone(obj.contact_phone)

    def get_expected_delivery_display(self, obj) -> str:
        return format_date_ist(obj.expected_delivery_date)

    def get_actual_delivery_display(self, obj) -> str:
        return format_datetime_ist(obj.actual_delivery_date)

    def get_dispatched_at_display(self, obj) -> str:
        return format_datetime_ist(obj.dispatched_at)

    def get_last_location_display(self, obj) -> str:
        return format_datetime_ist(obj.last_location_at)

    def get_is_location_stale(self, obj) -> bool:
        return is_timestamp_stale(obj.last_location_at)

    def validate_contact_phone(self, value: str) -> str:
        return normalize_indian_phone(value)


class PublicTrackingSerializer(serializers.ModelSerializer):
    """Public tracking exposes ONLY safe non-PII delivery metadata."""

    origin_city = serializers.CharField(source="origin_warehouse.city", read_only=True)
    origin_state = serializers.CharField(source="origin_warehouse.state", read_only=True)
    expected_delivery_display = serializers.SerializerMethodField()
    last_location_display = serializers.SerializerMethodField()
    is_location_stale = serializers.SerializerMethodField()
    events = serializers.SerializerMethodField()

    class Meta:
        model = Shipment
        fields = [
            "tracking_id",
            "status",
            "priority",
            "origin_city",
            "origin_state",
            "city",
            "state",
            "current_location_name",
            "origin_lat",
            "origin_lng",
            "dest_lat",
            "dest_lng",
            "current_lat",
            "current_lng",
            "last_location_at",
            "last_location_display",
            "is_location_stale",
            "tracking_interval_seconds",
            "is_simulated_tracking",
            "estimated_distance_km",
            "expected_delivery_date",
            "expected_delivery_display",
            "delay_reason",
            "events",
        ]

    def get_expected_delivery_display(self, obj) -> str:
        return format_date_ist(obj.expected_delivery_date)

    def get_last_location_display(self, obj) -> str:
        return format_datetime_ist(obj.last_location_at)

    def get_is_location_stale(self, obj) -> bool:
        return is_timestamp_stale(obj.last_location_at)

    def get_events(self, obj) -> list[dict]:
        return [
            {
                "new_status": ev.new_status,
                "location": ev.location,
                "description": ev.description,
                "timestamp_display": format_datetime_ist(ev.created_at),
            }
            for ev in obj.events.all()
        ]


class ShipmentEventWriteSerializer(serializers.Serializer):
    new_status = serializers.ChoiceField(choices=Shipment.Status.choices)
    location = serializers.CharField(required=False, allow_blank=True, default="")
    latitude = serializers.DecimalField(max_digits=9, decimal_places=6, required=False, allow_null=True)
    longitude = serializers.DecimalField(max_digits=9, decimal_places=6, required=False, allow_null=True)
    description = serializers.CharField(max_length=255)


class ShipmentAssignSerializer(serializers.Serializer):
    assigned_to = serializers.UUIDField(required=True)
    vehicle_number = serializers.CharField(required=False, allow_blank=True, default="")


class ShipmentDelaySerializer(serializers.Serializer):
    delay_reason = serializers.CharField(max_length=255)
    expected_delivery_date = serializers.DateField(required=False, allow_null=True)
    location = serializers.CharField(required=False, allow_blank=True, default="")


class ShipmentConfirmDeliverySerializer(serializers.Serializer):
    location = serializers.CharField(required=False, allow_blank=True, default="")
    delivery_notes = serializers.CharField(required=False, allow_blank=True, default="")
