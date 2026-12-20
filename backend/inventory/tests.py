from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from products.models import Product, ProductCategory
from users.constants import ROLE_WAREHOUSE_MANAGER
from users.models import Role, UserRole
from warehouses.models import Warehouse

from .models import Inventory, InventoryTransaction

User = get_user_model()


class InventoryTests(APITestCase):
    def setUp(self):
        call_command("seed_roles", verbosity=0)
        self.wm = User.objects.create_user(
            email="manasa@test.local", full_name="MANASA", password="StrongPassword!123"
        )
        UserRole.objects.create(user=self.wm, role=Role.objects.get(code=ROLE_WAREHOUSE_MANAGER))
        cat = ProductCategory.objects.create(name="Copy Paper", slug="copy-paper")
        self.product = Product.objects.create(
            sku="PPR-A4-80",
            name="A4 80 GSM",
            category=cat,
            selling_price_inr=Decimal("300.00"),
            cost_price_inr=Decimal("200.00"),
        )
        self.wh1 = Warehouse.objects.create(code="WH-BLR", name="Bengaluru", city="Bengaluru")
        self.wh2 = Warehouse.objects.create(code="WH-MYS", name="Mysuru", city="Mysuru")

    def test_stock_in_out_transfer_negative_guard_and_immutability(self):
        self.client.force_authenticate(user=self.wm)

        r_in = self.client.post(
            reverse("inventory-stock-in"),
            {"product": str(self.product.id), "warehouse": str(self.wh1.id), "quantity": 100},
            format="json",
        )
        self.assertEqual(r_in.status_code, status.HTTP_201_CREATED)

        # Negative stock prevented
        r_bad = self.client.post(
            reverse("inventory-stock-out"),
            {"product": str(self.product.id), "warehouse": str(self.wh1.id), "quantity": 150},
            format="json",
        )
        self.assertEqual(r_bad.status_code, status.HTTP_400_BAD_REQUEST)

        # Transfer 40 units BLR -> MYS
        r_tr = self.client.post(
            reverse("inventory-transfer"),
            {
                "product": str(self.product.id),
                "from_warehouse": str(self.wh1.id),
                "to_warehouse": str(self.wh2.id),
                "quantity": 40,
            },
            format="json",
        )
        self.assertEqual(r_tr.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Inventory.objects.get(product=self.product, warehouse=self.wh1).current_stock, 60)
        self.assertEqual(Inventory.objects.get(product=self.product, warehouse=self.wh2).current_stock, 40)

        # Ledger immutability
        tx = InventoryTransaction.objects.first()
        tx.reason = "Tampered"
        with self.assertRaises(ValidationError):
            tx.save()
        with self.assertRaises(ValidationError):
            tx.delete()
