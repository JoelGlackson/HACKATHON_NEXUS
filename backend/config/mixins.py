"""Abstract Indian address mixin reused across Customer, Warehouse, Supplier, Order, and Shipment models."""
from django.db import models

from .localization import validate_indian_pin_code


class IndianAddressMixin(models.Model):
    address_line1 = models.CharField(max_length=255, blank=True, default="")
    address_line2 = models.CharField(max_length=255, blank=True, default="")
    locality = models.CharField(max_length=120, blank=True, default="")
    city = models.CharField(max_length=100, default="Bengaluru")
    district = models.CharField(max_length=100, blank=True, default="Bengaluru Urban")
    state = models.CharField(max_length=100, default="Karnataka")
    pin_code = models.CharField(
        max_length=6,
        blank=True,
        default="",
        validators=[validate_indian_pin_code],
    )
    country = models.CharField(max_length=60, default="India")

    class Meta:
        abstract = True

    @property
    def formatted_address(self) -> str:
        parts = [
            self.address_line1,
            self.address_line2,
            self.locality,
            self.city,
            self.district if self.district and self.district != self.city else "",
            f"{self.state} - {self.pin_code}" if self.pin_code else self.state,
            self.country,
        ]
        return ", ".join(p for p in parts if p)
