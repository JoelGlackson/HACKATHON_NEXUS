"""Idempotent seed command for Raw Materials & Manufacturing Inputs inventory (DEV ONLY)."""
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from inventory.models import Inventory, InventoryTransaction
from inventory.services import apply_stock_in
from products.models import Product, ProductCategory
from warehouses.models import Warehouse


RAW_CATEGORIES = [
    ("raw-pulp-fiber", "Wood Pulp & Fiber", "Virgin hardwood/softwood pulp and recycled OCC fiber inputs"),
    ("raw-chemicals", "Chemicals & Additives", "Sizing agents, starch powders, and optical brighteners"),
    ("raw-coatings-fillers", "Coatings & Mineral Fillers", "GCC calcium carbonate and kaolin coating clay"),
    ("raw-packaging-cores", "Packaging & Core Inputs", "Heavy-duty paper core tubes and industrial pallet wrap"),
]

RAW_MATERIALS = [
    ("RAW-PLP-HW", "Bleached Hardwood Kraft Pulp", "raw-pulp-fiber", "Tonne", "61500.00", "55000.00", "5.00", 85, 20, 40, "WH-BLR-01"),
    ("RAW-PLP-SW", "Softwood Virgin Long-Fiber Pulp", "raw-pulp-fiber", "Tonne", "71000.00", "64500.00", "5.00", 28, 15, 35, "WH-BLR-01"),   # Low stock
    ("RAW-FLR-RC", "Recycled OCC Waste Paper Fiber", "raw-pulp-fiber", "Tonne", "20500.00", "17800.00", "5.00", 140, 25, 50, "WH-MYS-01"),
    ("RAW-CHM-AKD", "AKD Sizing Agent (200L Drum)", "raw-chemicals", "Drum", "24500.00", "21200.00", "18.00", 12, 10, 22, "WH-BLR-01"),      # Low stock
    ("RAW-CHM-ST", "Cationic Starch Powder (50kg Bag)", "raw-chemicals", "Bag", "3400.00", "2850.00", "12.00", 180, 30, 60, "WH-CHN-01"),
    ("RAW-CHM-OBA", "Optical Brightening Agent (100L)", "raw-chemicals", "Drum", "20200.00", "17900.00", "18.00", 42, 10, 20, "WH-HYD-01"),
    ("RAW-FIL-GCC", "Ground Calcium Carbonate (500kg)", "raw-coatings-fillers", "Bag", "6800.00", "5600.00", "5.00", 110, 20, 45, "WH-PNQ-01"),
    ("RAW-FIL-KL", "Kaolin Coating Clay (500kg Bag)", "raw-coatings-fillers", "Bag", "10400.00", "8900.00", "5.00", 16, 15, 30, "WH-MYS-01"),  # Critical/low stock
    ("RAW-PKG-CR", "Heavy-Duty Kraft Core Tubes (50pc)", "raw-packaging-cores", "Bundle", "2350.00", "1950.00", "12.00", 240, 40, 80, "WH-BLR-01"),
    ("RAW-PKG-SW", "Industrial Stretch Wrap Film", "raw-packaging-cores", "Roll", "1550.00", "1280.00", "18.00", 190, 30, 65, "WH-CHN-01"),
]


class Command(BaseCommand):
    help = "Replace/seed inventory exclusively with paper manufacturing raw materials & inputs (DEV ONLY)."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_raw_materials is restricted to development mode (DEBUG=True).")

        actor = User.objects.filter(email="warehouse@nexus-demo.local").first() or User.objects.filter(is_superuser=True).first()
        warehouses = {w.code: w for w in Warehouse.objects.all()}
        if not warehouses:
            self.stdout.write(self.style.WARNING("No warehouses found. Run seed_nexus_demo first."))
            return
        fallback_wh = next(iter(warehouses.values()))

        cats = {}
        for slug, name, desc in RAW_CATEGORIES:
            c, _ = ProductCategory.objects.get_or_create(slug=slug, defaults={"name": name, "description": desc})
            cats[slug] = c

        created_mats = 0
        for sku, name, cslug, uom, sell, cost, gst, qty, min_s, reorder, wh_code in RAW_MATERIALS:
            prod, created = Product.objects.update_or_create(
                sku=sku,
                defaults={
                    "name": name,
                    "product_type": Product.ProductType.RAW_MATERIAL,
                    "category": cats[cslug],
                    "unit_of_measurement": uom,
                    "selling_price_inr": Decimal(sell),
                    "cost_price_inr": Decimal(cost),
                    "gst_rate": Decimal(gst),
                    "currency": "INR",
                    "is_active": True,
                },
            )
            if created:
                created_mats += 1

            wh = warehouses.get(wh_code, fallback_wh)
            if not Inventory.objects.filter(product=prod, warehouse=wh).exists():
                apply_stock_in(
                    product=prod,
                    warehouse=wh,
                    quantity=qty,
                    actor=actor,
                    reference_number="RAW-OPENING",
                    reason="Opening raw material & manufacturing input stock",
                )
                Inventory.objects.filter(product=prod, warehouse=wh).update(
                    minimum_stock=min_s,
                    reorder_level=reorder,
                )

                # Seed 7 days of historical production consumption for Scikit-learn forecasting
                inv = Inventory.objects.get(product=prod, warehouse=wh)
                for days_ago in range(7, 0, -1):
                    used = max(1, (days_ago % 3) + (2 if qty > 60 else 1))
                    tx = InventoryTransaction.objects.create(
                        inventory=inv,
                        product=prod,
                        warehouse=wh,
                        transaction_type=InventoryTransaction.TransactionType.STOCK_OUT,
                        quantity=-used,
                        previous_stock=inv.current_stock + used,
                        updated_stock=inv.current_stock,
                        reference_number=f"PROD-D{days_ago}",
                        reason="Production line raw material consumption (demo)",
                        performed_by=actor,
                    )
                    InventoryTransaction.objects.filter(pk=tx.pk).update(
                        created_at=timezone.now() - timedelta(days=days_ago)
                    )

        self.stdout.write(
            self.style.SUCCESS(
                f"Raw materials & manufacturing inputs seeded ({created_mats} new SKUs; 10 total raw material inputs active)."
            )
        )
