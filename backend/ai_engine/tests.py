from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from inventory.models import Inventory
from products.models import Product, ProductCategory
from users.constants import ROLE_CUSTOMER, ROLE_SUPER_ADMIN
from users.models import Role, UserRole
from warehouses.models import Warehouse

User = get_user_model()


class AIAndAnalyticsTests(APITestCase):
    def setUp(self):
        call_command("seed_roles", verbosity=0)
        self.admin = User.objects.create_user(
            email="joel@test.local", full_name="JOEL Glackson", password="StrongPassword!123", is_staff=True
        )
        UserRole.objects.create(user=self.admin, role=Role.objects.get(code=ROLE_SUPER_ADMIN))
        self.customer = User.objects.create_user(
            email="rahul@test.local", full_name="RAHUL", password="StrongPassword!123"
        )
        UserRole.objects.create(user=self.customer, role=Role.objects.get(code=ROLE_CUSTOMER))
        cat = ProductCategory.objects.create(name="Chemicals & Additives", slug="raw-chemicals")
        p = Product.objects.create(
            sku="RAW-CHM-AKD",
            name="AKD Sizing Agent",
            product_type=Product.ProductType.RAW_MATERIAL,
            category=cat,
            unit_of_measurement="Drum (200L)",
            selling_price_inr=Decimal("24000"),
            cost_price_inr=Decimal("20500"),
        )
        wh = Warehouse.objects.create(code="WH-B", name="Bengaluru", city="Bengaluru", latitude=Decimal("12.9716"), longitude=Decimal("77.5946"))
        Inventory.objects.create(product=p, warehouse=wh, current_stock=10, reorder_level=50, minimum_stock=20)

    def test_staff_access_ai_control_tower_analytics_and_exports(self):
        # Customer is blocked from AI & Analytics
        self.client.force_authenticate(user=self.customer)
        self.assertEqual(self.client.get(reverse("ai-control-tower")).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.get(reverse("analytics-overview")).status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.admin)
        fc = self.client.get(reverse("ai-inventory-forecast"))
        self.assertEqual(fc.status_code, status.HTTP_200_OK)
        self.assertEqual(fc.data[0]["data_sufficiency"], "insufficient_data")

        ct = self.client.get(reverse("ai-control-tower"))
        self.assertEqual(ct.status_code, status.HTTP_200_OK)
        self.assertIn("recommendations", ct.data)

        ov = self.client.get(reverse("analytics-overview"))
        self.assertEqual(ov.status_code, status.HTTP_200_OK)
        self.assertEqual(ov.data["currency"], "INR")

        # CSV & PDF exports
        csv_resp = self.client.get(reverse("analytics-export", kwargs={"report_type": "inventory"}) + "?format=csv")
        self.assertEqual(csv_resp.status_code, status.HTTP_200_OK)
        self.assertIn("text/csv", csv_resp["Content-Type"])

        pdf_resp = self.client.get(reverse("analytics-export", kwargs={"report_type": "inventory"}) + "?format=pdf")
        self.assertEqual(pdf_resp.status_code, status.HTTP_200_OK)
        self.assertIn("application/pdf", pdf_resp["Content-Type"])
        self.assertTrue(pdf_resp.content.startswith(b"%PDF"))

        # Route optimization fallback works offline with transparent label
        from unittest.mock import patch

        with patch("ai_engine.routing_service.requests.get", side_effect=OSError("offline")):
            rt = self.client.post(
                reverse("ai-route-optimization"),
                {
                    "origin": {"label": "Bengaluru", "lat": 12.9716, "lng": 77.5946},
                    "stops": [
                        {"label": "Mysuru", "lat": 12.2958, "lng": 76.6394, "priority": "standard"},
                        {"label": "Chennai", "lat": 13.0827, "lng": 80.2707, "priority": "high"},
                    ],
                },
                format="json",
            )
            self.assertEqual(rt.status_code, status.HTTP_200_OK)
            self.assertEqual(rt.data["source"], "haversine_fallback_estimate")
            self.assertFalse(rt.data["traffic_included"])
