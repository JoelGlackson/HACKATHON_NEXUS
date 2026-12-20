import uuid

from django.conf import settings
from django.db import models


class Notification(models.Model):
    class Category(models.TextChoices):
        ORDERS = "orders", "Orders"
        SHIPMENTS = "shipments", "Shipments"
        INVENTORY = "inventory", "Inventory"
        SUPPLIERS = "suppliers", "Suppliers"
        PROCUREMENT = "procurement", "Procurement"
        WAREHOUSES = "warehouses", "Warehouses"
        AI = "ai", "AI Recommendations"
        SYSTEM = "system", "System Alerts"

    class Severity(models.TextChoices):
        INFO = "info", "Info"
        SUCCESS = "success", "Success"
        WARNING = "warning", "Warning"
        CRITICAL = "critical", "Critical"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    title = models.CharField(max_length=160)
    message = models.TextField()
    category = models.CharField(max_length=24, choices=Category.choices, default=Category.SYSTEM, db_index=True)
    severity = models.CharField(max_length=16, choices=Severity.choices, default=Severity.INFO)
    related_object_type = models.CharField(max_length=64, blank=True, default="")
    related_object_id = models.CharField(max_length=64, blank=True, default="")
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["recipient", "is_read", "-created_at"]),
        ]
