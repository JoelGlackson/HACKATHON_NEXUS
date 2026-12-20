from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import EmployeeProfile, Permission, Role, UserRole

User = get_user_model()


class PermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permission
        fields = ["id", "codename", "module", "description"]


class RoleSerializer(serializers.ModelSerializer):
    permissions = PermissionSerializer(many=True, read_only=True)
    user_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Role
        fields = ["id", "code", "name", "description", "is_system_role", "permissions", "user_count"]


class EmployeeProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmployeeProfile
        fields = ["employee_code", "department", "job_title", "manager", "hired_at"]


class UserSummarySerializer(serializers.ModelSerializer):
    roles = serializers.SerializerMethodField()
    role_details = serializers.SerializerMethodField()
    permissions = serializers.SerializerMethodField()
    employee_profile = EmployeeProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "full_name",
            "phone",
            "company_name",
            "avatar_color",
            "is_active",
            "is_email_verified",
            "is_demo_account",
            "employee_access_requested",
            "employee_approval_status",
            "roles",
            "role_details",
            "permissions",
            "employee_profile",
            "last_login",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "email", "is_demo_account", "last_login", "created_at", "updated_at"]

    def get_roles(self, obj) -> list[str]:
        return obj.get_role_codes()

    def get_role_details(self, obj) -> list[dict]:
        return [
            {"code": ur.role.code, "name": ur.role.name}
            for ur in obj.user_roles.select_related("role").all()
        ]

    def get_permissions(self, obj) -> list[str]:
        return obj.get_nexus_permissions()


class AdminCreateUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    roles = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        default=list,
    )
    department = serializers.CharField(required=False, allow_blank=True, default="")
    job_title = serializers.CharField(required=False, allow_blank=True, default="")
    employee_code = serializers.CharField(required=False, allow_blank=True, default="")

    class Meta:
        model = User
        fields = [
            "email",
            "full_name",
            "phone",
            "company_name",
            "password",
            "is_active",
            "is_email_verified",
            "roles",
            "department",
            "job_title",
            "employee_code",
        ]

    def validate_password(self, value: str) -> str:
        validate_password(value)
        return value

    def validate_roles(self, value: list[str]) -> list[str]:
        if not value:
            return ["employee"]
        existing = set(Role.objects.filter(code__in=value).values_list("code", flat=True))
        missing = [r for r in value if r not in existing]
        if missing:
            raise serializers.ValidationError(f"Unknown role(s): {', '.join(missing)}")
        return list(dict.fromkeys(value))


class AdminUpdateUserSerializer(serializers.ModelSerializer):
    department = serializers.CharField(required=False, allow_blank=True)
    job_title = serializers.CharField(required=False, allow_blank=True)
    employee_code = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    class Meta:
        model = User
        fields = [
            "full_name",
            "phone",
            "company_name",
            "is_active",
            "is_email_verified",
            "employee_approval_status",
            "department",
            "job_title",
            "employee_code",
        ]


class AssignRolesSerializer(serializers.Serializer):
    roles = serializers.ListField(
        child=serializers.CharField(),
        allow_empty=False,
    )

    def validate_roles(self, value: list[str]) -> list[str]:
        unique_codes = list(dict.fromkeys(code.strip() for code in value if code.strip()))
        if not unique_codes:
            raise serializers.ValidationError("At least one valid role code is required.")
        existing = set(Role.objects.filter(code__in=unique_codes).values_list("code", flat=True))
        missing = [c for c in unique_codes if c not in existing]
        if missing:
            raise serializers.ValidationError(f"Unknown role code(s): {', '.join(missing)}")
        return unique_codes


class UserRoleAssignmentSerializer(serializers.ModelSerializer):
    role_code = serializers.CharField(source="role.code", read_only=True)
    role_name = serializers.CharField(source="role.name", read_only=True)

    class Meta:
        model = UserRole
        fields = ["id", "role_code", "role_name", "assigned_at"]
