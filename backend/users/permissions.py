"""Server-side RBAC permission classes for Django REST Framework."""
from rest_framework.permissions import BasePermission

from .constants import ADMIN_ROLE_CODES, ROLE_SUPER_ADMIN, STAFF_ROLE_CODES


class IsSuperAdmin(BasePermission):
    message = "Only Super Administrators can perform this action."

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and (user.is_superuser or user.has_role(ROLE_SUPER_ADMIN))
        )


class IsOperationsOrSuperAdmin(BasePermission):
    message = "Administrator privileges are required to access this resource."

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.has_any_role(ADMIN_ROLE_CODES)
        )


class IsStaffMember(BasePermission):
    message = "Staff privileges are required to access this resource."

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.has_any_role(STAFF_ROLE_CODES)
        )


def HasAnyRole(*role_codes: str):
    """Factory creating a permission class requiring at least one of the specified roles."""

    class _RolePermission(BasePermission):
        message = f"Requires one of the following roles: {', '.join(role_codes)}."

        def has_permission(self, request, view) -> bool:
            user = request.user
            return bool(user and user.is_authenticated and user.has_any_role(role_codes))

    return _RolePermission


def HasNexusPermission(codename: str):
    """Factory creating a permission class requiring a granular NEXUS permission codename."""

    class _NexusPermission(BasePermission):
        message = f"Missing required permission: {codename}."

        def has_permission(self, request, view) -> bool:
            user = request.user
            return bool(user and user.is_authenticated and user.has_nexus_permission(codename))

    return _NexusPermission
