"""Shipment and ShipmentEvent models with Indian localization and coordinates."""
import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

from config.localization import INDIAN_CITIES, validate_indian_phone
from config.mixins import IndianAddressMixin
from customers.models import CustomerProfile
from orders.models import Order
from warehouses.models import Warehouse


class Shipment(IndianAddressMixin):
    class Status(models.TextChoices):
        CREATED = "created", "Created"
        CONFIRMED = "confirmed", "Confirmed"
        PACKED = "packed", "Packed"
        DISPATCHED = "dispatched", "Dispatched"
        IN_TRANSIT = "in_transit", "In Transit"
        OUT_FOR_DELIVERY = "out_for_delivery", "Out for Delivery"
        DELIVERED = "delivered", "Delivered"
        DELAYED = "delayed", "Delayed"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        STANDARD = "standard", "Standard"
        HIGH = "high", "High"
        EXPRESS = "express", "Express"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tracking_id = models.CharField(max_length=32, unique=True, db_index=True)
    order = models.ForeignKey(
        Order,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="shipments",
    )
    customer = models.ForeignKey(
        CustomerProfile,
        on_delete=models.PROTECT,
        related_name="shipments",
    )
    origin_warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="outgoing_shipments",
    )
    contact_phone = models.CharField(max_length=16, blank=True, default="", validators=[validate_indian_phone])

    # Geographic coordinates for Indian interactive map
    origin_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    origin_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    dest_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    dest_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    current_location_name = models.CharField(max_length=160, blank=True, default="")
    current_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    current_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    is_simulated_tracking = models.BooleanField(
        default=True,
        help_text="True when coordinates are simulated for demonstration (not live GPS hardware).",
    )
    estimated_distance_km = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)

    # Assignment & transport details
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_shipments",
    )
    vehicle_number = models.CharField(max_length=32, blank=True, default="")
    priority = models.CharField(max_length=16, choices=Priority.choices, default=Priority.STANDARD, db_index=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.CREATED, db_index=True)

    dispatched_at = models.DateTimeField(null=True, blank=True)
    last_location_at = models.DateTimeField(null=True, blank=True)
    tracking_interval_seconds = models.PositiveIntegerField(default=30)
    expected_delivery_date = models.DateField(null=True, blank=True)
    actual_delivery_date = models.DateTimeField(null=True, blank=True)
    delay_reason = models.CharField(max_length=255, blank=True, default="")
    delivery_notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "-created_at"]),
            models.Index(fields=["customer", "-created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.tracking_id} ({self.origin_warehouse.city} -> {self.city})"

    def _fill_missing_coords(self):
        if (self.origin_lat is None or self.origin_lng is None) and self.origin_warehouse_id:
            wh = self.origin_warehouse
            if wh.latitude is not None and wh.longitude is not None:
                self.origin_lat = wh.latitude
                self.origin_lng = wh.longitude
            elif wh.city in INDIAN_CITIES:
                self.origin_lat = INDIAN_CITIES[wh.city]["lat"]
                self.origin_lng = INDIAN_CITIES[wh.city]["lng"]

        if (self.dest_lat is None or self.dest_lng is None) and self.city in INDIAN_CITIES:
            self.dest_lat = INDIAN_CITIES[self.city]["lat"]
            self.dest_lng = INDIAN_CITIES[self.city]["lng"]

        if self.current_lat is None and self.origin_lat is not None:
            self.current_lat = self.origin_lat
            self.current_lng = self.origin_lng
            if not self.current_location_name:
                self.current_location_name = f"{self.origin_warehouse.name}, {self.origin_warehouse.city}"

    def save(self, *args, **kwargs):
        if not self.tracking_id:
            stamp = timezone.now().strftime("%Y%m%d")
            self.tracking_id = f"NXS-{stamp}-{uuid.uuid4().hex[:6].upper()}"
        self._fill_missing_coords()
        super().save(*args, **kwargs)


class ShipmentEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name="events")
    previous_status = models.CharField(max_length=24, blank=True, default="")
    new_status = models.CharField(max_length=24)
    location = models.CharField(max_length=160, blank=True, default="")
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    description = models.CharField(max_length=255)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"{self.shipment.tracking_id}: {self.new_status}"


class ShipmentLocationLog(models.Model):
    """Immutable GPS location breadcrumb trail for real devices, Android apps, or labeled demo simulators."""

    class Source(models.TextChoices):
        GPS_DEVICE = "gps_device", "Vehicle GPS Device"
        ANDROID_APP = "android_app", "Driver Android App"
        PROVIDER_API = "provider_api", "Third-Party GPS Provider API"
        SIMULATED = "simulated", "Simulated Demo Data"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name="location_logs")
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    speed_kmh = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    heading = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    accuracy_m = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    location_name = models.CharField(max_length=160, blank=True, default="")
    source = models.CharField(max_length=24, choices=Source.choices, default=Source.SIMULATED, db_index=True)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    recorded_at = models.DateTimeField(default=timezone.now, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-recorded_at"]
        indexes = [
            models.Index(fields=["shipment", "-recorded_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.shipment.tracking_id} @ ({self.latitude}, {self.longitude}) [{self.source}]"

