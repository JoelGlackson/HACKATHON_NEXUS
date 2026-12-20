from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from audit.models import AuditLog
from audit.services import log_audit_event
from users.constants import (
    ROLE_OPERATIONS_ADMIN,
    ROLE_SUPER_ADMIN,
    ROLE_WAREHOUSE_MANAGER,
    STAFF_ROLE_CODES,
)

from .models import Warehouse
from .serializers import WarehouseSerializer

WAREHOUSE_ADMINS = (ROLE_SUPER_ADMIN, ROLE_OPERATIONS_ADMIN, ROLE_WAREHOUSE_MANAGER)


class IsWarehouseManagerOrStaffRead(permissions.BasePermission):
    def has_permission(self, request, view) -> bool:
        user = request.user
        if not (user and user.is_authenticated):
            return False
        if request.method in permissions.SAFE_METHODS:
            return user.has_any_role(STAFF_ROLE_CODES)
        return user.has_any_role(WAREHOUSE_ADMINS)


@extend_schema_view(
    list=extend_schema(tags=["Warehouses"], summary="List Indian warehouse locations"),
    retrieve=extend_schema(tags=["Warehouses"], summary="Retrieve warehouse details"),
    create=extend_schema(tags=["Warehouses"], summary="Create warehouse"),
    partial_update=extend_schema(tags=["Warehouses"], summary="Update warehouse"),
)
class WarehouseViewSet(viewsets.ModelViewSet):
    serializer_class = WarehouseSerializer
    permission_classes = [IsWarehouseManagerOrStaffRead]
    search_fields = ["code", "name", "city", "state", "pin_code"]
    filterset_fields = ["state", "city", "is_active"]
    ordering_fields = ["name", "code", "total_capacity_units", "created_at"]

    def get_queryset(self):
        qs = Warehouse.objects.select_related("manager")
        if hasattr(Warehouse, "inventory_items"):
            qs = qs.prefetch_related("inventory_items")
        return qs

    def perform_create(self, serializer):
        wh = serializer.save()
        log_audit_event(
            action="warehouse.created",
            category=AuditLog.Category.INVENTORY,
            actor=self.request.user,
            resource_type="Warehouse",
            resource_id=wh.id,
            summary=f"Created warehouse {wh.code} ({wh.city})",
            request=self.request,
        )

    @extend_schema(tags=["Warehouses"], summary="Get warehouse stock inventory", responses={200: OpenApiTypes.OBJECT})
    @action(detail=True, methods=["get"], url_path="inventory")
    def inventory(self, request, pk=None):
        wh = self.get_object()
        try:
            from inventory.models import Inventory
            from inventory.serializers import InventorySerializer

            qs = Inventory.objects.select_related("product", "warehouse").filter(warehouse=wh)
            return Response(InventorySerializer(qs, many=True).data)
        except ImportError:
            return Response([])

    @extend_schema(tags=["Warehouses"], summary="Get warehouse operational performance metrics", responses={200: dict})
    @action(detail=True, methods=["get"], url_path="performance")
    def performance(self, request, pk=None):
        wh = self.get_object()
        used = wh.get_used_units()
        util = wh.get_utilization_pct()
        low_stock_count = 0
        outgoing = 0
        incoming = 0
        try:
            from inventory.models import Inventory

            inv = Inventory.objects.filter(warehouse=wh)
            low_stock_count = sum(1 for i in inv if i.available_stock <= i.reorder_level)
        except ImportError:
            pass
        try:
            from shipments.models import Shipment

            outgoing = Shipment.objects.filter(origin_warehouse=wh).count()
        except ImportError:
            pass
        try:
            from procurement.models import PurchaseOrder

            incoming = PurchaseOrder.objects.filter(
                destination_warehouse=wh,
                status__in=["approved", "ordered", "partially_received"],
            ).count()
        except ImportError:
            pass

        return Response(
            {
                "warehouse_id": str(wh.id),
                "code": wh.code,
                "name": wh.name,
                "city": wh.city,
                "total_capacity_units": wh.total_capacity_units,
                "used_capacity_units": used,
                "capacity_utilization_pct": util,
                "low_stock_products": low_stock_count,
                "outgoing_shipments": outgoing,
                "incoming_purchase_orders": incoming,
            }
        )
