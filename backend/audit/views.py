from django_filters import rest_framework as filters
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import mixins, viewsets

from users.permissions import IsOperationsOrSuperAdmin

from .models import AuditLog
from .serializers import AuditLogSerializer


class AuditLogFilter(filters.FilterSet):
    date_from = filters.IsoDateTimeFilter(field_name="created_at", lookup_expr="gte")
    date_to = filters.IsoDateTimeFilter(field_name="created_at", lookup_expr="lte")

    class Meta:
        model = AuditLog
        fields = ["category", "action", "resource_type", "actor_email"]


@extend_schema_view(
    list=extend_schema(tags=["Audit"], summary="List immutable audit log records"),
    retrieve=extend_schema(tags=["Audit"], summary="Retrieve single audit log record"),
)
class AuditLogViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """Read-only endpoint for viewing immutable audit logs (Admins only)."""

    queryset = AuditLog.objects.select_related("actor").all()
    serializer_class = AuditLogSerializer
    permission_classes = [IsOperationsOrSuperAdmin]
    filterset_class = AuditLogFilter
    search_fields = ["action", "actor_email", "resource_type", "resource_id", "summary"]
    ordering_fields = ["created_at", "action", "category"]
    ordering = ["-created_at"]
