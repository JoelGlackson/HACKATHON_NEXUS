"""Inventory and immutable InventoryTransaction models."""
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from products.models import Product
from warehouses.models import Warehouse


class Inventory(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="inventory_items")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="inventory_items")
    current_stock = models.PositiveIntegerField(default=0)
    reserved_stock = models.PositiveIntegerField(default=0)
    minimum_stock = models.PositiveIntegerField(default=20)
    maximum_stock = models.PositiveIntegerField(default=2000)
    reorder_level = models.PositiveIntegerField(default=50)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("product", "warehouse")
        ordering = ["warehouse__name", "product__name"]
        verbose_name_plural = "Inventory Records"
        indexes = [
            models.Index(fields=["warehouse", "product"]),
        ]

    @property
    def available_stock(self) -> int:
        return max(self.current_stock - self.reserved_stock, 0)

    @property
    def stock_status(self) -> str:
        avail = self.available_stock
        if avail <= 0:
            return "out_of_stock"
        if avail <= self.minimum_stock:
            return "critical"
        if avail <= self.reorder_level:
            return "low_stock"
        if self.current_stock >= self.maximum_stock:
            return "overstock"
        return "healthy"

    def __str__(self) -> str:
        return f"{self.product.sku} @ {self.warehouse.code}: {self.current_stock} (avail {self.available_stock})"


class InventoryTransaction(models.Model):
    """Immutable append-only stock movement ledger."""

    class TransactionType(models.TextChoices):
        STOCK_IN = "stock_in", "Stock In"
        STOCK_OUT = "stock_out", "Stock Out"
        TRANSFER_IN = "transfer_in", "Transfer In"
        TRANSFER_OUT = "transfer_out", "Transfer Out"
        ADJUSTMENT = "adjustment", "Adjustment"
        DAMAGED = "damaged", "Damaged"
        RESERVED = "reserved", "Reserved"
        RELEASED = "released", "Released"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    inventory = models.ForeignKey(Inventory, on_delete=models.PROTECT, related_name="transactions")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="inventory_transactions")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="inventory_transactions")
    transaction_type = models.CharField(max_length=20, choices=TransactionType.choices, db_index=True)
    quantity = models.IntegerField(help_text="Signed quantity change where applicable; positive magnitude for movement.")
    previous_stock = models.IntegerField()
    updated_stock = models.IntegerField()
    reference_number = models.CharField(max_length=64, blank=True, default="", db_index=True)
    related_order_id = models.CharField(max_length=64, blank=True, default="")
    related_po_id = models.CharField(max_length=64, blank=True, default="")
    reason = models.CharField(max_length=255, blank=True, default="")
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["product", "-created_at"]),
            models.Index(fields=["warehouse", "-created_at"]),
        ]

    def save(self, *args, **kwargs):
        if self.pk and InventoryTransaction.objects.filter(pk=self.pk).exists():
            raise ValidationError("Inventory transactions are immutable and cannot be modified.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Inventory transactions are immutable and cannot be deleted.")

    def __str__(self) -> str:
        return f"{self.transaction_type} {self.quantity} · {self.product.sku} @ {self.warehouse.code}"
