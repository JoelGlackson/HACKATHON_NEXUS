"""ProductCategory and Product models with INR decimal pricing."""
from decimal import Decimal
import uuid

from django.core.validators import MinValueValidator
from django.db import models


class ProductCategory(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=110, unique=True)
    description = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Product Categories"

    def __str__(self) -> str:
        return self.name


class Product(models.Model):
    class ProductType(models.TextChoices):
        FINISHED_GOOD = "finished_good", "Finished Paper Product"
        RAW_MATERIAL = "raw_material", "Raw Material / Manufacturing Input"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sku = models.CharField(max_length=48, unique=True, db_index=True)
    name = models.CharField(max_length=180, db_index=True)
    product_type = models.CharField(
        max_length=24,
        choices=ProductType.choices,
        default=ProductType.FINISHED_GOOD,
        db_index=True,
    )
    description = models.TextField(blank=True, default="")
    category = models.ForeignKey(
        ProductCategory,
        on_delete=models.PROTECT,
        related_name="products",
    )
    image_url = models.URLField(blank=True, default="")
    unit_of_measurement = models.CharField(max_length=32, default="Ream")
    selling_price_inr = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    cost_price_inr = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    gst_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("12.00"),
        help_text="Applicable Indian GST percentage (e.g., 12% for paper products).",
    )
    currency = models.CharField(max_length=3, default="INR")
    gsm_weight = models.PositiveIntegerField(null=True, blank=True, help_text="Paper GSM rating if applicable.")
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        indexes = [
            models.Index(fields=["category", "is_active"]),
        ]

    def __str__(self) -> str:
        return f"{self.sku} — {self.name}"
