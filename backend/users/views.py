from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count
from django_filters import rest_framework as filters
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.models import AuditLog
from audit.services import log_audit_event

from .constants import ROLE_CUSTOMER, ROLE_OPERATIONS_ADMIN, ROLE_SUPER_ADMIN, STAFF_ROLE_CODES
from .models import EmployeeProfile, Permission, Role, UserRole
from .permissions import IsOperationsOrSuperAdmin, IsSuperAdmin
from .serializers import (
    AdminCreateUserSerializer,
    AdminUpdateUserSerializer,
    AssignRolesSerializer,
    PermissionSerializer,
    RoleSerializer,
    UserSummarySerializer,
)

User = get_user_model()


class UserFilter(filters.FilterSet):
    role = filters.CharFilter(field_name="user_roles__role__code", lookup_expr="exact")

    class Meta:
        model = User
        fields = ["is_active", "is_email_verified", "employee_approval_status", "is_demo_account", "role"]


@extend_schema_view(
    list=extend_schema(tags=["Users & RBAC"], summary="List user accounts"),
    retrieve=extend_schema(tags=["Users & RBAC"], summary="Retrieve user account"),
    create=extend_schema(tags=["Users & RBAC"], summary="Create user account (Admin)"),
    partial_update=extend_schema(tags=["Users & RBAC"], summary="Update user account (Admin)"),
)
class UserViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    queryset = (
        User.objects.select_related("employee_profile")
        .prefetch_related("user_roles__role__permissions")
        .distinct()
    )
    permission_classes = [IsOperationsOrSuperAdmin]
    filterset_class = UserFilter
    search_fields = ["email", "full_name", "company_name", "phone"]
    ordering_fields = ["created_at", "full_name", "email", "last_login"]
    ordering = ["-created_at"]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_serializer_class(self):
        if self.action == "create":
            return AdminCreateUserSerializer
        if self.action in {"partial_update", "update"}:
            return AdminUpdateUserSerializer
        if self.action == "roles":
            return AssignRolesSerializer
        return UserSummarySerializer

    def _assert_can_assign_roles(self, actor, requested_roles: list[str], target_user=None):
        actor_is_super = actor.is_superuser or actor.has_role(ROLE_SUPER_ADMIN)
        privileged = {ROLE_SUPER_ADMIN, ROLE_OPERATIONS_ADMIN}
        if not actor_is_super and privileged.intersection(requested_roles):
            raise PermissionDenied("Only Super Administrators may grant administrator roles.")
        if target_user and not actor_is_super and target_user.has_role(ROLE_SUPER_ADMIN):
            raise PermissionDenied("Only Super Administrators may modify a Super Administrator account.")

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = AdminCreateUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        role_codes = data.pop("roles")
        department = data.pop("department", "")
        job_title = data.pop("job_title", "")
        employee_code = data.pop("employee_code", "")
        password = data.pop("password")

        self._assert_can_assign_roles(request.user, role_codes)

        is_staff_role = bool(set(role_codes).intersection(STAFF_ROLE_CODES))
        user = User.objects.create_user(
            password=password,
            is_staff=ROLE_SUPER_ADMIN in role_codes or ROLE_OPERATIONS_ADMIN in role_codes,
            employee_approval_status="approved" if is_staff_role else "none",
            **data,
        )
        roles = Role.objects.filter(code__in=role_codes)
        for role in roles:
            UserRole.objects.create(user=user, role=role, assigned_by=request.user)

        if is_staff_role:
            EmployeeProfile.objects.create(
                user=user,
                department=department,
                job_title=job_title,
                employee_code=employee_code or None,
            )

        log_audit_event(
            action="user.created",
            category=AuditLog.Category.USER,
            actor=request.user,
            resource_type="User",
            resource_id=user.id,
            summary=f"Created user {user.email} with roles {', '.join(role_codes)}",
            metadata={"roles": role_codes},
            request=request,
        )
        user.clear_role_cache()
        return Response(UserSummarySerializer(user).data, status=status.HTTP_201_CREATED)

    @transaction.atomic
    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        actor_is_super = request.user.is_superuser or request.user.has_role(ROLE_SUPER_ADMIN)
        if not actor_is_super and instance.has_role(ROLE_SUPER_ADMIN):
            raise PermissionDenied("Only Super Administrators may edit a Super Administrator account.")

        serializer = AdminUpdateUserSerializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)

        dept = data.pop("department", None)
        job_title = data.pop("job_title", None)
        emp_code = data.pop("employee_code", None)

        changed_fields = []
        for field, value in data.items():
            if getattr(instance, field) != value:
                setattr(instance, field, value)
                changed_fields.append(field)
        instance.save()

        if any(v is not None for v in (dept, job_title, emp_code)):
            emp, _ = EmployeeProfile.objects.get_or_create(user=instance)
            if dept is not None:
                emp.department = dept
            if job_title is not None:
                emp.job_title = job_title
            if emp_code is not None:
                emp.employee_code = emp_code or None
            emp.save()
            changed_fields.append("employee_profile")

        # Auto-grant employee role on explicit approval if user lacks any staff role
        if data.get("employee_approval_status") == "approved":
            if not instance.has_any_role(STAFF_ROLE_CODES):
                emp_role = Role.objects.filter(code="employee").first()
                if emp_role:
                    UserRole.objects.get_or_create(
                        user=instance, role=emp_role, defaults={"assigned_by": request.user}
                    )
                    EmployeeProfile.objects.get_or_create(user=instance)
                    changed_fields.append("roles:employee_added")

        log_audit_event(
            action="user.updated",
            category=AuditLog.Category.USER,
            actor=request.user,
            resource_type="User",
            resource_id=instance.id,
            summary=f"Updated user {instance.email}",
            metadata={"changed_fields": changed_fields},
            request=request,
        )
        instance.clear_role_cache()
        return Response(UserSummarySerializer(instance).data)

    @extend_schema(
        tags=["Users & RBAC"],
        summary="Assign or replace roles for a user",
        request=AssignRolesSerializer,
        responses={200: UserSummarySerializer},
    )
    @action(detail=True, methods=["patch"], url_path="roles")
    @transaction.atomic
    def roles(self, request, pk=None):
        target_user = self.get_object()
        serializer = AssignRolesSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        requested_codes = serializer.validated_data["roles"]

        previous_codes = sorted(target_user.get_role_codes())
        # Prevent non-super-admins from adding/removing privileged roles
        self._assert_can_assign_roles(request.user, requested_codes, target_user=target_user)
        removed_codes = set(previous_codes) - set(requested_codes)
        if not (request.user.is_superuser or request.user.has_role(ROLE_SUPER_ADMIN)):
            if {ROLE_SUPER_ADMIN, ROLE_OPERATIONS_ADMIN}.intersection(removed_codes):
                raise PermissionDenied("Only Super Administrators may revoke administrator roles.")

        # Prevent removing own super_admin role by accident
        if target_user.pk == request.user.pk and ROLE_SUPER_ADMIN in previous_codes and ROLE_SUPER_ADMIN not in requested_codes:
            return Response(
                {"error": {"code": "self_demotion_blocked", "message": "You cannot remove your own Super Admin role.", "details": None}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        roles_qs = list(Role.objects.filter(code__in=requested_codes))
        UserRole.objects.filter(user=target_user).exclude(role__in=roles_qs).delete()
        for role in roles_qs:
            UserRole.objects.get_or_create(
                user=target_user,
                role=role,
                defaults={"assigned_by": request.user},
            )

        # Keep staff flag & employee profile aligned with roles
        has_staff = bool(set(requested_codes).intersection(STAFF_ROLE_CODES))
        target_user.is_staff = bool(set(requested_codes).intersection({ROLE_SUPER_ADMIN, ROLE_OPERATIONS_ADMIN}))
        if has_staff and target_user.employee_approval_status in {"none", "pending"}:
            target_user.employee_approval_status = "approved"
            EmployeeProfile.objects.get_or_create(user=target_user)
        elif not has_staff and target_user.employee_approval_status == "approved" and ROLE_CUSTOMER in requested_codes:
            target_user.employee_approval_status = "none"
        target_user.save(update_fields=["is_staff", "employee_approval_status", "updated_at"])
        target_user.clear_role_cache()

        log_audit_event(
            action="rbac.roles_updated",
            category=AuditLog.Category.RBAC,
            actor=request.user,
            resource_type="User",
            resource_id=target_user.id,
            summary=f"Updated roles for {target_user.email}: {', '.join(requested_codes)}",
            metadata={"previous_roles": previous_codes, "new_roles": sorted(requested_codes)},
            request=request,
        )
        return Response(UserSummarySerializer(target_user).data)


@extend_schema_view(
    list=extend_schema(tags=["Users & RBAC"], summary="List all RBAC roles"),
    retrieve=extend_schema(tags=["Users & RBAC"], summary="Retrieve role details"),
)
class RoleViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    queryset = Role.objects.prefetch_related("permissions").annotate(
        user_count=Count("role_assignments", distinct=True)
    )
    serializer_class = RoleSerializer
    permission_classes = [IsOperationsOrSuperAdmin]
    pagination_class = None


@extend_schema_view(
    list=extend_schema(tags=["Users & RBAC"], summary="List granular RBAC permissions"),
)
class PermissionViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = Permission.objects.all()
    serializer_class = PermissionSerializer
    permission_classes = [IsSuperAdmin]
    pagination_class = None


class PlatformSummaryView(APIView):
    """Database-backed Phase 1 operational summary for dashboards."""

    permission_classes = [IsOperationsOrSuperAdmin]

    @extend_schema(
        tags=["Users & RBAC"],
        summary="Get database-backed Phase 1 platform summary",
        responses={200: dict},
    )
    def get(self, request):
        total_users = User.objects.count()
        active_users = User.objects.filter(is_active=True).count()
        verified_users = User.objects.filter(is_email_verified=True).count()
        pending_employee_approvals = User.objects.filter(employee_approval_status="pending").count()
        customers_count = User.objects.filter(user_roles__role__code=ROLE_CUSTOMER).distinct().count()
        employees_count = (
            User.objects.filter(user_roles__role__code__in=STAFF_ROLE_CODES).distinct().count()
        )
        roles_breakdown = list(
            Role.objects.annotate(user_count=Count("role_assignments", distinct=True))
            .values("code", "name", "user_count")
            .order_by("-user_count", "name")
        )
        recent_audit_count = AuditLog.objects.count()
        demo_accounts_count = User.objects.filter(is_demo_account=True).count()
        recent_events = [
            {
                "id": str(ev.id),
                "action": ev.action,
                "category": ev.category,
                "actor_email": ev.actor_email,
                "summary": ev.summary,
                "created_at": ev.created_at.isoformat(),
            }
            for ev in AuditLog.objects.all()[:8]
        ]

        return Response(
            {
                "users": {
                    "total": total_users,
                    "active": active_users,
                    "verified": verified_users,
                    "customers": customers_count,
                    "staff_and_admins": employees_count,
                    "pending_employee_approvals": pending_employee_approvals,
                    "demo_accounts": demo_accounts_count,
                },
                "roles": {
                    "total": Role.objects.count(),
                    "permissions_total": Permission.objects.count(),
                    "breakdown": roles_breakdown,
                },
                "audit": {
                    "total_events": recent_audit_count,
                    "recent_events": recent_events,
                },
            }
        )
