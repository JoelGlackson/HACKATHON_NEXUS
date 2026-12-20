"""End-to-end integration tests covering Workflows A-E, GPS, Traffic Routing, SMTP Templates, and Security."""
from datetime import timedelta
from decimal import Decimal
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.emails import send_password_changed_email, send_verification_email
from customers.models import CustomerProfile
from inventory.models import Inventory, InventoryTransaction
from notifications.email_service import send_operational_email
from notifications.services import create_notification
from products.models import Product, ProductCategory
from shipments.models import ShipmentLocationLog
from suppliers.models import Supplier
from users.constants import (
    ROLE_CUSTOMER,
    ROLE_EMPLOYEE,
    ROLE_LOGISTICS_MANAGER,
    ROLE_PROCUREMENT_MANAGER,
    ROLE_SUPER_ADMIN,
    ROLE_WAREHOUSE_MANAGER,
)
from users.models import Role, UserRole
from warehouses.models import Warehouse

User = get_user_model()


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class EndToEndIntegrationTests(APITestCase):
    def setUp(self):
        call_command("seed_roles", verbosity=0)

        def mk(email, name, role_code, phone="+919845011111"):
            u = User.objects.create_user(email=email, full_name=name, password="StrongPassword!123", phone=phone)
            UserRole.objects.create(user=u, role=Role.objects.get(code=role_code))
            return u

        self.admin = mk("joel@e2e.local", "JOEL Glackson", ROLE_SUPER_ADMIN, "+919845011001")
        self.wm = mk("manasa@e2e.local", "MANASA", ROLE_WAREHOUSE_MANAGER, "+919845011003")
        self.lm = mk("harish@e2e.local", "HARISH", ROLE_LOGISTICS_MANAGER, "+919845011004")
        self.pm = mk("arjun@e2e.local", "ARJUN", ROLE_PROCUREMENT_MANAGER, "+919845011005")
        self.driver = mk("priya@e2e.local", "PRIYA", ROLE_EMPLOYEE, "+919845011006")
        self.cust1 = mk("rahul@e2e.local", "RAHUL", ROLE_CUSTOMER, "+919880122001")
        self.cust2 = mk("ananya@e2e.local", "ANANYA", ROLE_CUSTOMER, "+919880122002")

        self.cp1 = CustomerProfile.objects.create(user=self.cust1, phone="+919880122001", city="Mysuru", state="Karnataka", pin_code="570001")
        self.wh = Warehouse.objects.create(code="WH-BLR-E2E", name="Peenya Hub", city="Bengaluru", state="Karnataka", pin_code="560058", latitude=Decimal("13.0285"), longitude=Decimal("77.5197"))
        self.cat_fg = ProductCategory.objects.create(name="Office Paper", slug="office-paper")
        self.cat_rm = ProductCategory.objects.create(name="Wood Pulp", slug="wood-pulp")
        self.fg = Product.objects.create(sku="FG-A4", name="A4 Copier", product_type="finished_good", category=self.cat_fg, selling_price_inr=Decimal("265.00"), cost_price_inr=Decimal("195.00"))
        self.rm = Product.objects.create(sku="RM-PULP", name="Hardwood Pulp", product_type="raw_material", category=self.cat_rm, selling_price_inr=Decimal("58000.00"), cost_price_inr=Decimal("52000.00"))
        self.inv = Inventory.objects.create(product=self.rm, warehouse=self.wh, current_stock=15, minimum_stock=20, reorder_level=40)
        self.sup = Supplier.objects.create(supplier_code="SUP-E2E", name="Kaveri Mills (Demo)", phone="+919845091001", city="Mandya", state="Karnataka", pin_code="571401")

    def test_workflow_a_order_shipment_gps_security_and_delivery(self):
        # Customer places order
        self.client.force_authenticate(user=self.cust1)
        ord_res = self.client.post(
            reverse("order-list"),
            {"items": [{"product": str(self.fg.id), "quantity": 5}], "contact_phone": "9880122001", "city": "Mysuru", "state": "Karnataka", "pin_code": "570001"},
            format="json",
        )
        self.assertEqual(ord_res.status_code, status.HTTP_201_CREATED)
        order_id = ord_res.data["id"]

        # Logistics creates shipment and assigns driver
        self.client.force_authenticate(user=self.lm)
        sh_res = self.client.post(
            reverse("shipment-list"),
            {"order": order_id, "customer": str(self.cp1.id), "origin_warehouse": str(self.wh.id), "city": "Mysuru", "state": "Karnataka", "pin_code": "570001"},
            format="json",
        )
        self.assertEqual(sh_res.status_code, status.HTTP_201_CREATED)
        sid = sh_res.data["id"]
        tid = sh_res.data["tracking_id"]
        self.client.post(reverse("shipment-assign", kwargs={"pk": sid}), {"assigned_to": str(self.driver.id), "vehicle_number": "KA-01-NX-2026"}, format="json")

        # Unauthorized customer blocked from GPS update
        self.client.force_authenticate(user=self.cust1)
        blocked = self.client.post(reverse("shipment-gps-update", kwargs={"pk": sid}), {"latitude": "12.7150", "longitude": "77.2810"}, format="json")
        self.assertEqual(blocked.status_code, status.HTTP_403_FORBIDDEN)

        # Assigned driver pushes invalid coords -> 400
        self.client.force_authenticate(user=self.driver)
        bad_gps = self.client.post(reverse("shipment-gps-update", kwargs={"pk": sid}), {"latitude": "199.0", "longitude": "77.2810"}, format="json")
        self.assertEqual(bad_gps.status_code, status.HTTP_400_BAD_REQUEST)

        # Assigned driver pushes valid real GPS fix
        good_gps = self.client.post(
            reverse("shipment-gps-update", kwargs={"pk": sid}),
            {"latitude": "12.715000", "longitude": "77.281000", "speed_kmh": "52.5", "location_name": "Ramanagara NH-275", "source": "android_app"},
            format="json",
        )
        self.assertEqual(good_gps.status_code, status.HTTP_201_CREATED)
        self.assertFalse(good_gps.data["outside_india_warning"])
        self.assertEqual(ShipmentLocationLog.objects.filter(shipment_id=sid).count(), 1)

        # Customer reads own location history; cust2 cannot
        self.client.force_authenticate(user=self.cust1)
        self.assertEqual(len(self.client.get(reverse("shipment-location-history", kwargs={"pk": sid})).data), 1)
        self.client.force_authenticate(user=self.cust2)
        self.assertEqual(self.client.get(reverse("shipment-location-history", kwargs={"pk": sid})).status_code, status.HTTP_404_NOT_FOUND)

        # Confirm delivery syncs Order -> delivered
        self.client.force_authenticate(user=self.driver)
        deliv = self.client.post(reverse("shipment-confirm-delivery", kwargs={"pk": sid}), {"delivery_notes": "Handed over"}, format="json")
        self.assertEqual(deliv.status_code, status.HTTP_200_OK)
        self.assertFalse(deliv.data["is_simulated_tracking"])
        self.client.force_authenticate(user=self.cust1)
        self.assertEqual(self.client.get(reverse("order-detail", kwargs={"pk": order_id})).data["status"], "delivered")

        # Public tracking strips PII
        self.client.force_authenticate(user=None)
        pub = self.client.get(reverse("shipment-public-track", kwargs={"tracking_id": tid}))
        self.assertEqual(pub.status_code, status.HTTP_200_OK)
        self.assertNotIn("contact_phone", pub.data)
        self.assertNotIn("assigned_to_name", pub.data)

    def test_workflow_b_and_e_low_stock_forecast_po_receive(self):
        # Seed 6 days of raw material consumption
        for d in range(6, 0, -1):
            tx = InventoryTransaction.objects.create(
                inventory=self.inv, product=self.rm, warehouse=self.wh,
                transaction_type="stock_out", quantity=-3, previous_stock=18, updated_stock=15,
                reference_number=f"PROD-{d}", performed_by=self.wm,
            )
            InventoryTransaction.objects.filter(pk=tx.pk).update(created_at=timezone.now() - timedelta(days=d))

        self.client.force_authenticate(user=self.pm)
        alerts = self.client.get(reverse("inventory-alerts")).data
        self.assertEqual(len(alerts), 1)
        fc = self.client.get(reverse("ai-inventory-forecast")).data
        self.assertEqual(fc[0]["model_version"], "sklearn-linear-reg-v1")
        self.assertGreater(fc[0]["suggested_reorder_qty"], 0)

        po = self.client.post(
            reverse("purchase-order-list"),
            {"supplier": str(self.sup.id), "destination_warehouse": str(self.wh.id), "expected_delivery_date": (timezone.localdate() + timedelta(days=3)).isoformat(), "items": [{"product": str(self.rm.id), "ordered_quantity": 50}]},
            format="json",
        )
        po_id = po.data["id"]
        item_id = po.data["items"][0]["id"]
        self.client.post(reverse("purchase-order-approve", kwargs={"pk": po_id}))
        self.client.post(reverse("purchase-order-receive", kwargs={"pk": po_id}), {"items": [{"item_id": item_id, "received_quantity": 50, "rejected_quantity": 0}]}, format="json")
        self.inv.refresh_from_db()
        self.assertEqual(self.inv.current_stock, 65)

    def test_notifications_user_isolation(self):
        n1 = create_notification(recipient=self.cust1, title="For Rahul", message="Private", category="orders")
        self.client.force_authenticate(user=self.cust2)
        self.assertEqual(self.client.get(reverse("notification-list")).data["count"], 0)
        self.assertEqual(self.client.patch(reverse("notification-mark-read", kwargs={"pk": n1.id})).status_code, status.HTTP_404_NOT_FOUND)

    def test_traffic_aware_mapbox_routing_mock(self):
        fake_resp = MagicMock()
        fake_resp.status_code = 200
        fake_resp.json.return_value = {
            "routes": [
                {"distance": 148000, "duration": 10800, "geometry": {"coordinates": [[77.59, 12.97], [76.64, 12.29]]}},
                {"distance": 162000, "duration": 12000, "geometry": {"coordinates": [[77.59, 12.97], [77.1, 12.6], [76.64, 12.29]]}},
            ]
        }
        with override_settings(MAPBOX_ACCESS_TOKEN="test-key-never-real", ROUTING_PROVIDER="mapbox"):
            with patch("ai_engine.routing_service.requests.get", return_value=fake_resp):
                self.client.force_authenticate(user=self.lm)
                r = self.client.post(
                    reverse("ai-route-optimization"),
                    {"origin": {"label": "Bengaluru", "lat": 12.97, "lng": 77.59}, "stops": [{"label": "Mysuru", "lat": 12.29, "lng": 76.64}]},
                    format="json",
                )
                self.assertEqual(r.status_code, status.HTTP_200_OK)
                self.assertEqual(r.data["route_mode"], "live_traffic")
                self.assertTrue(r.data["traffic_included"])
                self.assertEqual(len(r.data["alternatives"]), 1)

    def test_smtp_html_and_text_email_templates_and_dedupe(self):
        mail.outbox.clear()
        send_verification_email(user=self.cust1, raw_token="tok-abc-123")
        self.assertEqual(len(mail.outbox), 1)
        self.assertTrue(mail.outbox[0].alternatives)

        sent1 = send_operational_email(
            to_email=self.cust1.email,
            recipient_name=self.cust1.full_name,
            subject="Low Stock Alert",
            badge="Inventory Alert",
            heading="RAW-PLP-HW below reorder",
            message="Please review procurement.",
            details=[("Warehouse", "WH-BLR-01"), ("Available", "15 Tonnes")],
            dedupe_key="test-dedupe-1",
        )
        sent2 = send_operational_email(
            to_email=self.cust1.email,
            recipient_name=self.cust1.full_name,
            subject="Low Stock Alert",
            badge="Inventory Alert",
            heading="RAW-PLP-HW below reorder",
            message="Duplicate check.",
            dedupe_key="test-dedupe-1",
        )
        self.assertTrue(sent1)
        self.assertFalse(sent2)
        send_password_changed_email(user=self.cust1)
        self.assertEqual(len(mail.outbox), 3)

    def test_health_endpoint_reports_integrations(self):
        r = self.client.get(reverse("health-check"))
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual(r.data["timezone"], "Asia/Kolkata")
        for section in ("database", "redis", "email", "gps", "routing"):
            self.assertIn(section, r.data)
