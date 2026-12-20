from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from audit.models import AuditLog
from audit.services import log_audit_event
from users.constants import (
    ROLE_OPERATIONS_ADMIN,
    ROLE_PROCUREMENT_MANAGER,
    ROLE_SUPER_ADMIN,
    STAFF_ROLE_CODES,
)

from .models import Supplier, SupplierDelivery
from .scorecard import compute_supplier_scorecard
from .serializers import SupplierDeliverySerializer, SupplierSerializer

PROCUREMENT_WRITERS = (ROLE_SUPER_ADMIN, ROLE_OPERATIONS_ADMIN, ROLE_PROCUREMENT_MANAGER)


class IsProcurementManagerOrStaffRead(permissions.BasePermission):
    def has_permission(self, request, view) -> bool:
        user = request.user
        if not (user and user.is_authenticated):
            return False
        if request.method in permissions.SAFE_METHODS:
            return user.has_any_role(STAFF_ROLE_CODES)
        return user.has_any_role(PROCUREMENT_WRITERS)


@extend_schema_view(
    list=extend_schema(tags=["Suppliers"], summary="List Indian suppliers"),
    retrieve=extend_schema(tags=["Suppliers"], summary="Retrieve supplier details"),
    create=extend_schema(tags=["Suppliers"], summary="Register supplier"),
    partial_update=extend_schema(tags=["Suppliers"], summary="Update supplier"),
)
class SupplierViewSet(viewsets.ModelViewSet):
    serializer_class = SupplierSerializer
    permission_classes = [IsProcurementManagerOrStaffRead]
    queryset = Supplier.objects.prefetch_related("deliveries")
    search_fields = ["supplier_code", "name", "contact_person", "city", "state", "category"]
    filterset_fields = ["state", "city", "category", "is_active"]
    ordering_fields = ["name", "supplier_code", "created_at"]

    def perform_create(self, serializer):
        supplier = serializer.save()
        log_audit_event(
            action="supplier.created",
            category=AuditLog.Category.SUPPLIER,
            actor=self.request.user,
            resource_type="Supplier",
            resource_id=supplier.id,
            summary=f"Registered supplier {supplier.supplier_code} ({supplier.name})",
            request=self.request,
        )

    @extend_schema(tags=["Suppliers"], summary="Get weighted supplier performance scorecard", responses={200: dict})
    @action(detail=True, methods=["get"], url_path="scorecard")
    def scorecard(self, request, pk=None):
        supplier = self.get_object()
        return Response(compute_supplier_scorecard(supplier))

    @extend_schema(tags=["Suppliers"], summary="Compare all active supplier scorecards", responses={200: OpenApiTypes.OBJECT})
    @action(detail=False, methods=["get"], url_path="compare")
    def compare(self, request):
        suppliers = self.get_queryset().filter(is_active=True)
        scorecards = [compute_supplier_scorecard(s) for s in suppliers]
        scorecards.sort(
            key=lambda sc: sc["overall_reliability_score"] if sc["overall_reliability_score"] is not None else -1,
            reverse=True,
        )
        return Response(scorecards)

    @extend_schema(tags=["Suppliers"], summary="List or record deliveries for a supplier", responses={200: SupplierDeliverySerializer(many=True)})
    @action(detail=True, methods=["get", "post"], url_path="deliveries")
    def deliveries(self, request, pk=None):
        supplier = self.get_object()
        if request.method == "GET":
            return Response(SupplierDeliverySerializer(supplier.deliveries.all(), many=True).data)
        data = dict(request.data)
        data["supplier"] = str(supplier.id)
        s = SupplierDeliverySerializer(data=data)
        s.is_valid(raise_exception=True)
        delivery = s.save()
        return Response(SupplierDeliverySerializer(delivery).data, status=status.HTTP_201_CREATED)
