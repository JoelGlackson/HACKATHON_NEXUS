from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from audit.models import AuditLog
from users.constants import ROLE_CUSTOMER, ROLE_SUPER_ADMIN
from users.models import Role, UserRole

User = get_user_model()


@override_settings(
    REST_FRAMEWORK={
        "DEFAULT_AUTHENTICATION_CLASSES": (
            "rest_framework_simplejwt.authentication.JWTAuthentication",
        ),
        "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
        "EXCEPTION_HANDLER": "config.exceptions.nexus_exception_handler",
        "DEFAULT_THROTTLE_CLASSES": (),
        "DEFAULT_THROTTLE_RATES": {"auth": "1000/minute", "anon": "1000/minute", "user": "1000/minute"},
        "DEFAULT_PAGINATION_CLASS": "config.pagination.StandardResultsSetPagination",
        "PAGE_SIZE": 20,
    },
    EXPOSE_DEV_AUTH_TOKENS=True,
)
class AuthenticationTests(APITestCase):
    def setUp(self):
        from django.core.management import call_command

        call_command("seed_roles", verbosity=0)

    def test_public_registration_assigns_only_customer_role(self):
        response = self.client.post(
            reverse("auth-register"),
            {
                "email": "buyer@example.com",
                "full_name": "Test Buyer",
                "company_name": "PaperCo",
                "password": "StrongPassword!123",
                "confirm_password": "StrongPassword!123",
                "roles": [ROLE_SUPER_ADMIN],  # Attempted escalation must be ignored
                "is_staff": True,
                "is_superuser": True,
                "request_employee_access": True,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email="buyer@example.com")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertEqual(user.get_role_codes(), [ROLE_CUSTOMER])
        self.assertEqual(user.employee_approval_status, "pending")
        self.assertFalse(user.is_email_verified)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertIn("dev_verification_token", response.data)
        self.assertTrue(AuditLog.objects.filter(action="auth.register", actor=user).exists())

    def test_email_verification_token_is_single_use(self):
        reg = self.client.post(
            reverse("auth-register"),
            {
                "email": "verifyme@example.com",
                "full_name": "Verify Me",
                "password": "StrongPassword!123",
                "confirm_password": "StrongPassword!123",
            },
            format="json",
        )
        token = reg.data["dev_verification_token"]

        ok = self.client.post(reverse("auth-verify-email"), {"token": token}, format="json")
        self.assertEqual(ok.status_code, status.HTTP_200_OK)
        self.assertTrue(User.objects.get(email="verifyme@example.com").is_email_verified)

        reused = self.client.post(reverse("auth-verify-email"), {"token": token}, format="json")
        self.assertEqual(reused.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_refresh_and_logout_lifecycle(self):
        user = User.objects.create_user(
            email="login@example.com",
            full_name="Login User",
            password="StrongPassword!123",
        )
        UserRole.objects.create(user=user, role=Role.objects.get(code=ROLE_CUSTOMER))

        bad = self.client.post(
            reverse("auth-login"),
            {"email": "login@example.com", "password": "wrong"},
            format="json",
        )
        self.assertEqual(bad.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertTrue(AuditLog.objects.filter(action="auth.login_failed").exists())

        good = self.client.post(
            reverse("auth-login"),
            {"email": "login@example.com", "password": "StrongPassword!123"},
            format="json",
        )
        self.assertEqual(good.status_code, status.HTTP_200_OK)
        access = good.data["access"]
        refresh = good.data["refresh"]

        # Profile read & update
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        profile = self.client.get(reverse("auth-profile"))
        self.assertEqual(profile.status_code, status.HTTP_200_OK)
        self.assertEqual(profile.data["email"], "login@example.com")

        patched = self.client.patch(
            reverse("auth-profile"),
            {"company_name": "Updated Paperworks"},
            format="json",
        )
        self.assertEqual(patched.status_code, status.HTTP_200_OK)
        self.assertEqual(patched.data["company_name"], "Updated Paperworks")

        # Refresh token rotation
        refreshed = self.client.post(
            reverse("auth-token-refresh"),
            {"refresh": refresh},
            format="json",
        )
        self.assertEqual(refreshed.status_code, status.HTTP_200_OK)
        new_refresh = refreshed.data["refresh"]

        # Logout blacklists the active refresh token
        logout_resp = self.client.post(
            reverse("auth-logout"),
            {"refresh": new_refresh},
            format="json",
        )
        self.assertEqual(logout_resp.status_code, status.HTTP_200_OK)

        # Reusing blacklisted refresh fails
        again = self.client.post(
            reverse("auth-token-refresh"),
            {"refresh": new_refresh},
            format="json",
        )
        self.assertEqual(again.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_forgot_and_reset_password_flow(self):
        user = User.objects.create_user(
            email="reset@example.com",
            full_name="Reset User",
            password="OldPassword!123",
        )
        forgot = self.client.post(
            reverse("auth-forgot-password"),
            {"email": "reset@example.com"},
            format="json",
        )
        self.assertEqual(forgot.status_code, status.HTTP_200_OK)
        token = forgot.data["dev_reset_token"]

        reset = self.client.post(
            reverse("auth-reset-password"),
            {
                "token": token,
                "new_password": "NewPassword!456",
                "confirm_password": "NewPassword!456",
            },
            format="json",
        )
        self.assertEqual(reset.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertTrue(user.check_password("NewPassword!456"))

        # Expired token cannot be reused
        reused = self.client.post(
            reverse("auth-reset-password"),
            {
                "token": token,
                "new_password": "AnotherPassword!789",
                "confirm_password": "AnotherPassword!789",
            },
            format="json",
        )
        self.assertEqual(reused.status_code, status.HTTP_400_BAD_REQUEST)

    def test_expired_action_token_rejected(self):
        from accounts.models import ActionToken

        user = User.objects.create_user(
            email="exp@example.com",
            full_name="Expired User",
            password="StrongPassword!123",
        )
        token_obj, raw = ActionToken.issue(user=user, purpose=ActionToken.Purpose.EMAIL_VERIFY, ttl_hours=1)
        token_obj.expires_at = timezone.now() - timedelta(minutes=5)
        token_obj.save(update_fields=["expires_at"])

        res = self.client.post(reverse("auth-verify-email"), {"token": raw}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
