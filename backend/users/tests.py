from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from audit.models import AuditLog
from users.constants import (
    ROLE_CUSTOMER,
    ROLE_EMPLOYEE,
    ROLE_OPERATIONS_ADMIN,
    ROLE_SUPER_ADMIN,
)
from users.models import Role, UserRole

User = get_user_model()


class RBACTests(APITestCase):
    def setUp(self):
        call_command("seed_roles", verbosity=0)

        self.super_admin = User.objects.create_user(
            email="super@test.local", full_name="Super Admin", password="StrongPassword!123", is_staff=True
        )
        UserRole.objects.create(user=self.super_admin, role=Role.objects.get(code=ROLE_SUPER_ADMIN))

        self.ops_admin = User.objects.create_user(
            email="ops@test.local", full_name="Ops Admin", password="StrongPassword!123", is_staff=True
        )
        UserRole.objects.create(user=self.ops_admin, role=Role.objects.get(code=ROLE_OPERATIONS_ADMIN))

        self.customer = User.objects.create_user(
            email="cust@test.local", full_name="Customer", password="StrongPassword!123"
        )
        UserRole.objects.create(user=self.customer, role=Role.objects.get(code=ROLE_CUSTOMER))

    def test_customer_cannot_access_admin_endpoints(self):
        self.client.force_authenticate(user=self.customer)
        self.assertEqual(self.client.get(reverse("user-list")).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.get(reverse("role-list")).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.get(reverse("audit-log-list")).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.get(reverse("platform-summary")).status_code, status.HTTP_403_FORBIDDEN)

    def test_ops_admin_cannot_grant_super_admin_role(self):
        self.client.force_authenticate(user=self.ops_admin)
        resp = self.client.patch(
            reverse("user-roles", kwargs={"pk": self.customer.pk}),
            {"roles": [ROLE_SUPER_ADMIN]},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_super_admin_can_assign_dual_customer_and_employee_roles(self):
        self.client.force_authenticate(user=self.super_admin)
        resp = self.client.patch(
            reverse("user-roles", kwargs={"pk": self.customer.pk}),
            {"roles": [ROLE_CUSTOMER, ROLE_EMPLOYEE]},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.customer.refresh_from_db()
        self.customer.clear_role_cache()
        self.assertEqual(set(self.customer.get_role_codes()), {ROLE_CUSTOMER, ROLE_EMPLOYEE})
        self.assertTrue(AuditLog.objects.filter(action="rbac.roles_updated", resource_id=str(self.customer.id)).exists())

    def test_super_admin_cannot_remove_own_super_admin_role(self):
        self.client.force_authenticate(user=self.super_admin)
        resp = self.client.patch(
            reverse("user-roles", kwargs={"pk": self.super_admin.pk}),
            {"roles": [ROLE_EMPLOYEE]},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_platform_summary_returns_real_database_counts(self):
        self.client.force_authenticate(user=self.super_admin)
        resp = self.client.get(reverse("platform-summary"))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["users"]["total"], 3)
        self.assertEqual(resp.data["roles"]["total"], 7)
