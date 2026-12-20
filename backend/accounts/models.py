"""Custom User model and single-use hashed ActionToken model."""
import hashlib
import secrets
import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.utils import timezone


AVATAR_PALETTE = [
    "#4F46E5",
    "#06B6D4",
    "#8B5CF6",
    "#10B981",
    "#F59E0B",
    "#172554",
    "#0EA5E9",
]


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email: str, password: str | None = None, **extra_fields):
        if not email:
            raise ValueError("Email address is required.")
        normalized_email = self.normalize_email(email).lower().strip()
        extra_fields.setdefault("is_active", True)
        if "avatar_color" not in extra_fields:
            idx = int(hashlib.md5(normalized_email.encode("utf-8")).hexdigest()[:4], 16) % len(AVATAR_PALETTE)
            extra_fields["avatar_color"] = AVATAR_PALETTE[idx]
        user = self.model(email=normalized_email, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, email: str, password: str, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_email_verified", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        user = self.create_user(email, password, **extra_fields)
        # Ensure super_admin role is attached if roles table exists
        try:
            from users.models import Role, UserRole

            role, _ = Role.objects.get_or_create(
                code="super_admin",
                defaults={
                    "name": "Super Admin",
                    "description": "Complete system access across all NEXUS modules.",
                    "is_system_role": True,
                },
            )
            UserRole.objects.get_or_create(user=user, role=role)
        except Exception:
            pass
        return user


class User(AbstractBaseUser, PermissionsMixin):
    """Primary identity entity for all NEXUS actors."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, max_length=255, db_index=True)
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=32, blank=True, default="")
    company_name = models.CharField(max_length=150, blank=True, default="")
    avatar_color = models.CharField(max_length=16, default="#4F46E5")

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_email_verified = models.BooleanField(default=False)
    is_demo_account = models.BooleanField(default=False, db_index=True)

    # Employee approval workflow: public signup creates customer account only.
    employee_access_requested = models.BooleanField(default=False)
    employee_approval_status = models.CharField(
        max_length=20,
        choices=[
            ("none", "Not Requested"),
            ("pending", "Pending Approval"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
        ],
        default="none",
        db_index=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["is_active", "employee_approval_status"]),
        ]

    def __str__(self) -> str:
        return f"{self.full_name} <{self.email}>"

    def get_role_codes(self) -> list[str]:
        if hasattr(self, "_cached_role_codes"):
            return self._cached_role_codes
        codes = list(self.user_roles.select_related("role").values_list("role__code", flat=True))
        self._cached_role_codes = codes
        return codes

    def clear_role_cache(self):
        if hasattr(self, "_cached_role_codes"):
            delattr(self, "_cached_role_codes")

    def has_role(self, code: str) -> bool:
        return code in self.get_role_codes()

    def has_any_role(self, codes: set[str] | list[str] | tuple[str, ...]) -> bool:
        if self.is_superuser:
            return True
        user_codes = set(self.get_role_codes())
        return bool(user_codes.intersection(codes))

    def get_nexus_permissions(self) -> list[str]:
        if self.is_superuser or self.has_role("super_admin"):
            from users.models import Permission

            return list(Permission.objects.values_list("codename", flat=True).order_by("codename"))
        return sorted(
            set(
                self.user_roles.values_list("role__permissions__codename", flat=True).exclude(
                    role__permissions__codename__isnull=True
                )
            )
        )

    def has_nexus_permission(self, codename: str) -> bool:
        if self.is_superuser or self.has_role("super_admin"):
            return True
        return codename in self.get_nexus_permissions()


class ActionToken(models.Model):
    """Single-use SHA-256 hashed tokens for email verification & password resets."""

    class Purpose(models.TextChoices):
        EMAIL_VERIFY = "email_verify", "Email Verification"
        PASSWORD_RESET = "password_reset", "Password Reset"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="action_tokens",
    )
    purpose = models.CharField(max_length=32, choices=Purpose.choices, db_index=True)
    token_hash = models.CharField(max_length=64, unique=True, db_index=True)
    expires_at = models.DateTimeField(db_index=True)
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    @staticmethod
    def hash_raw_token(raw_token: str) -> str:
        return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

    @classmethod
    def issue(cls, *, user: User, purpose: str, ttl_hours: int) -> tuple["ActionToken", str]:
        # Invalidate previous unused tokens for the same user & purpose
        cls.objects.filter(user=user, purpose=purpose, used_at__isnull=True).update(
            used_at=timezone.now()
        )
        raw_token = secrets.token_urlsafe(32)
        instance = cls.objects.create(
            user=user,
            purpose=purpose,
            token_hash=cls.hash_raw_token(raw_token),
            expires_at=timezone.now() + timedelta(hours=ttl_hours),
        )
        return instance, raw_token

    @classmethod
    def consume(cls, *, raw_token: str, purpose: str) -> User | None:
        token_hash = cls.hash_raw_token(raw_token.strip())
        now = timezone.now()
        token = (
            cls.objects.select_related("user")
            .filter(
                token_hash=token_hash,
                purpose=purpose,
                used_at__isnull=True,
                expires_at__gt=now,
            )
            .first()
        )
        if not token:
            return None
        token.used_at = now
        token.save(update_fields=["used_at"])
        return token.user
