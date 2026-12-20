"""Warehouse model localized for India with real coordinates."""
import uuid

from django.conf import settings
from django.db import models

from config.localization import validate_indian_phone
from config.mixins import IndianAddressMixin


class Warehouse(IndianAddressMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=24, unique=True, db_index=True)
    name = models.CharField(max_length=150)
    contact_phone = models.CharField(max_length=16, blank=True, default="", validators=[validate_indian_phone])
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="managed_warehouses",
    )
    total_capacity_units = models.PositiveIntegerField(
        default=10000,
        help_text="Maximum storage capacity in standard paper units (reams/cartons).",
    )
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.code} — {self.name} ({self.city})"

    def get_used_units(self) -> int:
        if hasattr(self, "inventory_items"):
            return int(sum(item.current_stock for item in self.inventory_items.all()))
        return 0

    def get_utilization_pct(self) -> float | None:
        if not self.total_capacity_units:
            return None
        used = self.get_used_units()
        return round((used / self.total_capacity_units) * 100, 1)
