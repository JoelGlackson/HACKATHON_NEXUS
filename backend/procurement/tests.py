from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from inventory.models import Inventory
from products.models import Product, ProductCategory
from suppliers.models import Supplier
from users.constants import ROLE_PROCUREMENT_MANAGER
from users.models import Role, UserRole
from warehouses.models import Warehouse

User = get_user_model()


class ProcurementAndScorecardTests(APITestCase):
    def setUp(self):
        call_command("seed_roles", verbosity=0)
        self.pm = User.objects.create_user(
            email="arjun@test.local", full_name="ARJUN", password="StrongPassword!123"
        )
        UserRole.objects.create(user=self.pm, role=Role.objects.get(code=ROLE_PROCUREMENT_MANAGER))
        cat = ProductCategory.objects.create(name="Packaging", slug="packaging")
        self.product = Product.objects.create(
            sku="RAW-CHM-ST",
            name="Cationic Starch Powder",
            product_type=Product.ProductType.RAW_MATERIAL,
            category=cat,
            unit_of_measurement="Bag (50kg)",
            selling_price_inr=Decimal("3200.00"),
            cost_price_inr=Decimal("2700.00"),
        )
        self.wh = Warehouse.objects.create(code="WH-CHN", name="Chennai Hub", city="Chennai", state="Tamil Nadu")
        self.supplier = Supplier.objects.create(
            supplier_code="SUP-KA-01",
            name="Kaveri Paper Mills (Demo)",
            phone="+919845099888",
            city="Mysuru",
            state="Karnataka",
            pin_code="570016",
            is_demo_supplier=True,
        )

    def test_po_approval_receiving_updates_inventory_and_scorecard(self):
        self.client.force_authenticate(user=self.pm)
        # Before deliveries, scorecard honestly reports insufficient_data
        empty_sc = self.client.get(reverse("supplier-scorecard", kwargs={"pk": self.supplier.id}))
        self.assertEqual(empty_sc.data["data_sufficiency"], "insufficient_data")
        self.assertIsNone(empty_sc.data["overall_reliability_score"])

        expected = (timezone.localdate() + timedelta(days=2)).isoformat()
        po_resp = self.client.post(
            reverse("purchase-order-list"),
            {
                "supplier": str(self.supplier.id),
                "destination_warehouse": str(self.wh.id),
                "expected_delivery_date": expected,
                "items": [{"product": str(self.product.id), "ordered_quantity": 100}],
            },
            format="json",
        )
        self.assertEqual(po_resp.status_code, status.HTTP_201_CREATED)
        po_id = po_resp.data["id"]
        item_id = po_resp.data["items"][0]["id"]

        self.assertEqual(self.client.post(reverse("purchase-order-approve", kwargs={"pk": po_id})).status_code, status.HTTP_200_OK)

        # Cannot over-receive
        over = self.client.post(
            reverse("purchase-order-receive", kwargs={"pk": po_id}),
            {"items": [{"item_id": item_id, "received_quantity": 120, "rejected_quantity": 0}]},
            format="json",
        )
        self.assertEqual(over.status_code, status.HTTP_400_BAD_REQUEST)

        # Partial receive: 60 received, 5 rejected -> 55 accepted into inventory
        recv = self.client.post(
            reverse("purchase-order-receive", kwargs={"pk": po_id}),
            {"items": [{"item_id": item_id, "received_quantity": 60, "rejected_quantity": 5}]},
            format="json",
        )
        self.assertEqual(recv.status_code, status.HTTP_200_OK)
        self.assertEqual(recv.data["status"], "partially_received")
        self.assertEqual(Inventory.objects.get(product=self.product, warehouse=self.wh).current_stock, 55)

        # Scorecard now computes a real weighted score from delivery history
        sc = self.client.get(reverse("supplier-scorecard", kwargs={"pk": self.supplier.id}))
        self.assertEqual(sc.data["total_deliveries_recorded"], 1)
        self.assertIsNotNone(sc.data["overall_reliability_score"])
