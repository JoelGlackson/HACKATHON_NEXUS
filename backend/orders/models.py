"""Order, OrderItem, and OrderStatusEvent models with Indian localization and INR decimals."""
from decimal import Decimal
import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from config.localization import validate_indian_phone
from config.mixins import IndianAddressMixin
from customers.models import CustomerProfile
from products.models import Product


class Order(IndianAddressMixin):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        PROCESSING = "processing", "Processing"
        PACKED = "packed", "Packed"
        DISPATCHED = "dispatched", "Dispatched"
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"

    VALID_TRANSITIONS: dict[str, set[str]] = {
        Status.PENDING: {Status.CONFIRMED, Status.CANCELLED},
        Status.CONFIRMED: {Status.PROCESSING, Status.CANCELLED},
        Status.PROCESSING: {Status.PACKED, Status.CANCELLED},
        Status.PACKED: {Status.DISPATCHED},
        Status.DISPATCHED: {Status.DELIVERED},
        Status.DELIVERED: set(),
        Status.CANCELLED: set(),
    }

    CANCELLABLE_STATUSES = {Status.PENDING, Status.CONFIRMED, Status.PROCESSING}

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order_number = models.CharField(max_length=32, unique=True, db_index=True)
    customer = models.ForeignKey(
        CustomerProfile,
        on_delete=models.PROTECT,
        related_name="orders",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders_created",
    )
    contact_phone = models.CharField(max_length=16, blank=True, default="", validators=[validate_indian_phone])
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    currency = models.CharField(max_length=3, default="INR")
    subtotal_inr = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    tax_inr = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    total_inr = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    expected_delivery_date = models.DateField(null=True, blank=True)
    order_date = models.DateTimeField(default=timezone.now, db_index=True)
    notes = models.TextField(blank=True, default="")
    cancellation_reason = models.CharField(max_length=255, blank=True, default="")
    inventory_reserved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-order_date"]
        indexes = [
            models.Index(fields=["status", "-order_date"]),
            models.Index(fields=["customer", "-order_date"]),
        ]

    def __str__(self) -> str:
        return f"{self.order_number} ({self.status})"

    def save(self, *args, **kwargs):
        if not self.order_number:
            stamp = timezone.now().strftime("%y%m%d")
            self.order_number = f"ORD-{stamp}-{uuid.uuid4().hex[:5].upper()}"
        super().save(*args, **kwargs)

    def can_transition_to(self, next_status: str) -> bool:
        return next_status in self.VALID_TRANSITIONS.get(self.status, set())


class OrderItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_items")
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    unit_price_inr = models.DecimalField(max_digits=12, decimal_places=2)
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("12.00"))
    tax_inr = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    line_total_inr = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta:
        unique_together = ("order", "product")

    def __str__(self) -> str:
        return f"{self.order.order_number} · {self.product.sku} x{self.quantity}"


class OrderStatusEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="timeline")
    previous_status = models.CharField(max_length=20, blank=True, default="")
    new_status = models.CharField(max_length=20)
    note = models.CharField(max_length=255, blank=True, default="")
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"{self.order.order_number}: {self.previous_status} -> {self.new_status}"
