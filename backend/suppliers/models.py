"""Supplier and SupplierDelivery models with Indian localization."""
import uuid

from django.db import models

from config.localization import validate_indian_phone
from config.mixins import IndianAddressMixin


class Supplier(IndianAddressMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    supplier_code = models.CharField(max_length=24, unique=True, db_index=True)
    name = models.CharField(max_length=180, db_index=True)
    contact_person = models.CharField(max_length=120, blank=True, default="")
    phone = models.CharField(max_length=16, blank=True, default="", validators=[validate_indian_phone])
    email = models.EmailField(blank=True, default="")
    gst_number = models.CharField(max_length=20, blank=True, default="")
    category = models.CharField(max_length=80, default="Paper Mill")
    is_active = models.BooleanField(default=True, db_index=True)
    is_demo_supplier = models.BooleanField(default=False)
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.supplier_code} — {self.name}"


class SupplierDelivery(models.Model):
    class DeliveryStatus(models.TextChoices):
        ON_TIME = "on_time", "On Time"
        DELAYED = "delayed", "Delayed"
        PARTIAL = "partial", "Partial"
        REJECTED = "rejected", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name="deliveries")
    purchase_order_ref = models.CharField(max_length=40, blank=True, default="", db_index=True)
    expected_delivery_date = models.DateField()
    actual_delivery_date = models.DateField()
    ordered_quantity = models.PositiveIntegerField(default=0)
    received_quantity = models.PositiveIntegerField(default=0)
    accepted_quantity = models.PositiveIntegerField(default=0)
    rejected_quantity = models.PositiveIntegerField(default=0)
    delay_days = models.IntegerField(default=0)
    status = models.CharField(max_length=20, choices=DeliveryStatus.choices, default=DeliveryStatus.ON_TIME)
    quality_notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-actual_delivery_date", "-created_at"]

    def save(self, *args, **kwargs):
        if self.expected_delivery_date and self.actual_delivery_date:
            self.delay_days = max((self.actual_delivery_date - self.expected_delivery_date).days, 0)
        if self.rejected_quantity > 0 and self.accepted_quantity == 0:
            self.status = self.DeliveryStatus.REJECTED
        elif self.received_quantity < self.ordered_quantity:
            self.status = self.DeliveryStatus.PARTIAL
        elif self.delay_days > 0:
            self.status = self.DeliveryStatus.DELAYED
        else:
            self.status = self.DeliveryStatus.ON_TIME
        super().save(*args, **kwargs)
