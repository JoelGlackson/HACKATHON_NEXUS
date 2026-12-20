from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from customers.models import CustomerProfile
from users.constants import ROLE_CUSTOMER, ROLE_LOGISTICS_MANAGER
from users.models import Role, UserRole
from warehouses.models import Warehouse

from .models import Shipment

User = get_user_model()


class ShipmentTests(APITestCase):
    def setUp(self):
        call_command("seed_roles", verbosity=0)
        self.logistics = User.objects.create_user(
            email="harish@test.local", full_name="HARISH", password="StrongPassword!123"
        )
        UserRole.objects.create(user=self.logistics, role=Role.objects.get(code=ROLE_LOGISTICS_MANAGER))

        self.cust_user = User.objects.create_user(
            email="rahul@test.local", full_name="RAHUL", password="StrongPassword!123", phone="+919880112233"
        )
        UserRole.objects.create(user=self.cust_user, role=Role.objects.get(code=ROLE_CUSTOMER))
        self.customer = CustomerProfile.objects.create(user=self.cust_user, phone="+919880112233", city="Mysuru")

        self.wh = Warehouse.objects.create(
            code="WH-BLR-01", name="Bengaluru Central Hub", city="Bengaluru", state="Karnataka", pin_code="560058"
        )

    def test_shipment_creation_delay_confirm_and_public_track_no_pii(self):
        self.client.force_authenticate(user=self.logistics)
        created = self.client.post(
            reverse("shipment-list"),
            {
                "customer": str(self.customer.id),
                "origin_warehouse": str(self.wh.id),
                "address_line1": "12 MG Road",
                "city": "Mysuru",
                "state": "Karnataka",
                "pin_code": "570001",
                "contact_phone": "9880112233",
                "priority": "high",
            },
            format="json",
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        sid = created.data["id"]
        tid = created.data["tracking_id"]
        self.assertTrue(tid.startswith("NXS-"))
        self.assertGreater(float(created.data["estimated_distance_km"]), 100)

        delayed = self.client.post(
            reverse("shipment-report-delay", kwargs={"pk": sid}),
            {"delay_reason": "Highway maintenance near Ramanagara"},
            format="json",
        )
        self.assertEqual(delayed.status_code, status.HTTP_200_OK)
        self.assertEqual(delayed.data["status"], "delayed")

        delivered = self.client.post(
            reverse("shipment-confirm-delivery", kwargs={"pk": sid}),
            {"delivery_notes": "Signed by store manager."},
            format="json",
        )
        self.assertEqual(delivered.status_code, status.HTTP_200_OK)
        self.assertEqual(delivered.data["status"], "delivered")

        # Public tracking hides PII
        self.client.force_authenticate(user=None)
        pub = self.client.get(reverse("shipment-public-track", kwargs={"tracking_id": tid}))
        self.assertEqual(pub.status_code, status.HTTP_200_OK)
        self.assertNotIn("contact_phone", pub.data)
        self.assertNotIn("address_line1", pub.data)
        self.assertTrue(pub.data["is_simulated_tracking"])
