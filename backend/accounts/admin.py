from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import ActionToken, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ("-created_at",)
    list_display = (
        "email",
        "full_name",
        "is_active",
        "is_email_verified",
        "employee_approval_status",
        "is_demo_account",
    )
    list_filter = ("is_active", "is_email_verified", "employee_approval_status", "is_demo_account")
    search_fields = ("email", "full_name", "company_name")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Profile", {"fields": ("full_name", "phone", "company_name", "avatar_color")}),
        (
            "Status & Access",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "is_email_verified",
                    "is_demo_account",
                    "employee_access_requested",
                    "employee_approval_status",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        ("Timestamps", {"fields": ("last_login",)}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "full_name", "password1", "password2", "is_active"),
            },
        ),
    )


@admin.register(ActionToken)
class ActionTokenAdmin(admin.ModelAdmin):
    list_display = ("user", "purpose", "expires_at", "used_at", "created_at")
    list_filter = ("purpose",)
    search_fields = ("user__email",)
    readonly_fields = ("token_hash", "created_at")
