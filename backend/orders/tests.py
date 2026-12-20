from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from config.localization import format_inr, normalize_indian_phone, validate_indian_pin_code
from customers.models import CustomerProfile
from products.models import Product, ProductCategory
from users.constants import ROLE_CUSTOMER, ROLE_OPERATIONS_ADMIN
from users.models import Role, UserRole

from .models import Order

User = get_user_model()


class IndiaLocalizationTests(APITestCase):
    def test_phone_normalization_and_validation(self):
        self.assertEqual(normalize_indian_phone("9876543210"), "+919876543210")
        self.assertEqual(normalize_indian_phone("+91 98765 43210"), "+919876543210")
        self.assertEqual(normalize_indian_phone("09876543210"), "+919876543210")
        with self.assertRaises(ValidationError):
            normalize_indian_phone("1234567890")
        with self.assertRaises(ValidationError):
            normalize_indian_phone("98765")

    def test_pin_code_validation(self):
        validate_indian_pin_code("560001")
        with self.assertRaises(ValidationError):
            validate_indian_pin_code("056001")
        with self.assertRaises(ValidationError):
            validate_indian_pin_code("56001")

    def test_inr_indian_grouping(self):
        self.assertEqual(format_inr(Decimal("1500")), "₹1,500.00")
        self.assertEqual(format_inr(Decimal("25000")), "₹25,000.00")
        self.assertEqual(format_inr(Decimal("125000")), "₹1,25,000.00")
        self.assertEqual(format_inr(Decimal("12345678.5")), "₹1,23,45,678.50")


class OrderWorkflowTests(APITestCase):
    def setUp(self):
        call_command("seed_roles", verbosity=0)
        self.cat = ProductCategory.objects.create(name="Copy Paper", slug="copy-paper")
        self.product = Product.objects.create(
            sku="PPR-A4-75",
            name="A4 Copy Paper 75 GSM",
            category=self.cat,
            unit_of_measurement="Ream",
            selling_price_inr=Decimal("250.00"),
            cost_price_inr=Decimal("180.00"),
            gst_rate=Decimal("12.00"),
        )
        self.cust1 = User.objects.create_user(
            email="rahul@test.local", full_name="RAHUL", password="StrongPassword!123", phone="+919880111111"
        )
        UserRole.objects.create(user=self.cust1, role=Role.objects.get(code=ROLE_CUSTOMER))
        self.cust2 = User.objects.create_user(
            email="ananya@test.local", full_name="ANANYA", password="StrongPassword!123", phone="+919880222222"
        )
        UserRole.objects.create(user=self.cust2, role=Role.objects.get(code=ROLE_CUSTOMER))
        self.ops = User.objects.create_user(
            email="usha@test.local", full_name="USHA", password="StrongPassword!123", is_staff=True
        )
        UserRole.objects.create(user=self.ops, role=Role.objects.get(code=ROLE_OPERATIONS_ADMIN))

    def test_order_calculates_server_side_inr_totals_and_isolates_customers(self):
        self.client.force_authenticate(user=self.cust1)
        resp = self.client.post(
            reverse("order-list"),
            {
                "items": [{"product": str(self.product.id), "quantity": 10}],
                "unit_price_inr": "1.00",  # Tampered price must be ignored
                "contact_phone": "9880111111",
                "city": "Bengaluru",
                "state": "Karnataka",
                "pin_code": "560001",
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Decimal(resp.data["subtotal_inr"]), Decimal("2500.00"))
        self.assertEqual(Decimal(resp.data["tax_inr"]), Decimal("300.00"))
        self.assertEqual(Decimal(resp.data["total_inr"]), Decimal("2800.00"))
        self.assertEqual(resp.data["contact_phone"], "+919880111111")

        order_id = resp.data["id"]
        # Second customer cannot read or cancel cust1's order
        self.client.force_authenticate(user=self.cust2)
        self.assertEqual(self.client.get(reverse("order-detail", kwargs={"pk": order_id})).status_code, status.HTTP_404_NOT_FOUND)

    def test_order_lifecycle_validation_and_cancellation(self):
        self.client.force_authenticate(user=self.cust1)
        create = self.client.post(
            reverse("order-list"),
            {"items": [{"product": str(self.product.id), "quantity": 4}], "pin_code": "570001", "city": "Mysuru"},
            format="json",
        )
        order_id = create.data["id"]

        # Customer cannot transition status directly
        self.assertEqual(
            self.client.patch(reverse("order-update-status", kwargs={"pk": order_id}), {"status": "confirmed"}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Ops Admin cannot jump pending -> dispatched
        self.client.force_authenticate(user=self.ops)
        invalid = self.client.patch(
            reverse("order-update-status", kwargs={"pk": order_id}),
            {"status": "dispatched"},
            format="json",
        )
        self.assertEqual(invalid.status_code, status.HTTP_400_BAD_REQUEST)

        # Valid sequence: pending -> confirmed -> processing -> packed -> dispatched
        for st in ("confirmed", "processing", "packed", "dispatched"):
            r = self.client.patch(reverse("order-update-status", kwargs={"pk": order_id}), {"status": st}, format="json")
            self.assertEqual(r.status_code, status.HTTP_200_OK)

        # Dispatched order cannot be cancelled
        cant_cancel = self.client.post(reverse("order-cancel", kwargs={"pk": order_id}), {"reason": "Late"}, format="json")
        self.assertEqual(cant_cancel.status_code, status.HTTP_400_BAD_REQUEST)

    def test_support_ticket_isolation(self):
        self.client.force_authenticate(user=self.cust1)
        t = self.client.post(
            reverse("support-ticket-list"),
            {"subject": "Paper quality inquiry", "description": "Need GSM certificate.", "priority": "high"},
            format="json",
        )
        self.assertEqual(t.status_code, status.HTTP_201_CREATED)
        tid = t.data["id"]
        self.client.force_authenticate(user=self.cust2)
        self.assertEqual(self.client.get(reverse("support-ticket-detail", kwargs={"pk": tid})).status_code, status.HTTP_404_NOT_FOUND)
