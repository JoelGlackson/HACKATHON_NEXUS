from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from users.constants import ROLE_SUPER_ADMIN
from users.models import Role, UserRole

from .models import AuditLog
from .services import log_audit_event

User = get_user_model()


class AuditLogTests(APITestCase):
    def setUp(self):
        call_command("seed_roles", verbosity=0)
        self.admin = User.objects.create_user(
            email="audit-admin@test.local",
            full_name="Audit Admin",
            password="StrongPassword!123",
            is_staff=True,
        )
        UserRole.objects.create(user=self.admin, role=Role.objects.get(code=ROLE_SUPER_ADMIN))

    def test_audit_log_is_immutable(self):
        entry = log_audit_event(
            action="test.created",
            category=AuditLog.Category.SYSTEM,
            actor=self.admin,
            summary="Immutable record",
        )
        entry.summary = "Tampered"
        with self.assertRaises(ValidationError):
            entry.save()
        with self.assertRaises(ValidationError):
            entry.delete()

    def test_audit_log_api_is_read_only_for_admins(self):
        log_audit_event(action="test.event", category=AuditLog.Category.SYSTEM, actor=self.admin)
        self.client.force_authenticate(user=self.admin)
        listing = self.client.get(reverse("audit-log-list"))
        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(listing.data["count"], 1)

        post_resp = self.client.post(reverse("audit-log-list"), {"action": "fake"}, format="json")
        self.assertEqual(post_resp.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
