"""PurchaseOrder and PurchaseOrderItem models in INR."""
from decimal import Decimal
import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from products.models import Product
from suppliers.models import Supplier
from warehouses.models import Warehouse


class PurchaseOrder(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SUBMITTED = "submitted", "Submitted"
        APPROVED = "approved", "Approved"
        ORDERED = "ordered", "Ordered"
        PARTIALLY_RECEIVED = "partially_received", "Partially Received"
        RECEIVED = "received", "Received"
        CANCELLED = "cancelled", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    po_number = models.CharField(max_length=32, unique=True, db_index=True)
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="purchase_orders")
    destination_warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="purchase_orders")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_purchase_orders",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_purchase_orders",
    )
    order_date = models.DateField(default=timezone.localdate)
    expected_delivery_date = models.DateField()
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.DRAFT, db_index=True)
    currency = models.CharField(max_length=3, default="INR")
    subtotal_inr = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    tax_inr = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    total_inr = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-order_date", "-created_at"]

    def __str__(self) -> str:
        return f"{self.po_number} ({self.supplier.name})"

    def save(self, *args, **kwargs):
        if not self.po_number:
            stamp = timezone.now().strftime("%y%m%d")
            self.po_number = f"PO-{stamp}-{uuid.uuid4().hex[:5].upper()}"
        super().save(*args, **kwargs)


class PurchaseOrderItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="po_items")
    ordered_quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    received_quantity = models.PositiveIntegerField(default=0)
    unit_cost_inr = models.DecimalField(max_digits=12, decimal_places=2)
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("12.00"))
    tax_inr = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    line_total_inr = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta:
        unique_together = ("purchase_order", "product")

    @property
    def outstanding_quantity(self) -> int:
        return max(self.ordered_quantity - self.received_quantity, 0)
