"""Immutable AuditLog model."""
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class AuditLog(models.Model):
    """Append-only record of sensitive authentication, RBAC, and operational events."""

    class Category(models.TextChoices):
        AUTH = "auth", "Authentication"
        USER = "user", "User Management"
        RBAC = "rbac", "Roles & Permissions"
        SYSTEM = "system", "System"
        ORDER = "order", "Orders"
        SHIPMENT = "shipment", "Shipments"
        INVENTORY = "inventory", "Inventory"
        SUPPLIER = "supplier", "Suppliers"
        PROCUREMENT = "procurement", "Procurement"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    actor_email = models.EmailField(blank=True, default="")
    action = models.CharField(max_length=100, db_index=True)
    category = models.CharField(
        max_length=32,
        choices=Category.choices,
        default=Category.SYSTEM,
        db_index=True,
    )
    resource_type = models.CharField(max_length=100, blank=True, default="", db_index=True)
    resource_id = models.CharField(max_length=128, blank=True, default="", db_index=True)
    summary = models.CharField(max_length=255, blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["category", "-created_at"]),
            models.Index(fields=["resource_type", "resource_id"]),
        ]

    def __str__(self) -> str:
        actor_label = self.actor_email or "anonymous"
        return f"[{self.created_at:%Y-%m-%d %H:%M}] {actor_label}: {self.action}"

    def save(self, *args, **kwargs):
        if self.pk and AuditLog.objects.filter(pk=self.pk).exists():
            raise ValidationError("Audit log entries are immutable and cannot be modified.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Audit log entries are immutable and cannot be deleted.")
