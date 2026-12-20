from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from config.localization import format_inr
from users.constants import (
    ROLE_EMPLOYEE,
    ROLE_OPERATIONS_ADMIN,
    ROLE_SUPER_ADMIN,
    ROLE_WAREHOUSE_MANAGER,
    STAFF_ROLE_CODES,
)

from .models import Inventory, InventoryTransaction
from .serializers import (
    InventorySerializer,
    InventoryTransactionSerializer,
    StockAdjustmentSerializer,
    StockMovementSerializer,
    StockTransferSerializer,
)
from .services import apply_adjustment, apply_stock_in, apply_stock_out, apply_transfer

INVENTORY_WRITERS = (ROLE_SUPER_ADMIN, ROLE_OPERATIONS_ADMIN, ROLE_WAREHOUSE_MANAGER, ROLE_EMPLOYEE)


class IsInventoryStaff(permissions.BasePermission):
    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated and request.user.has_any_role(STAFF_ROLE_CODES))


@extend_schema_view(
    list=extend_schema(tags=["Inventory"], summary="List multi-warehouse inventory records"),
    retrieve=extend_schema(tags=["Inventory"], summary="Retrieve single inventory record"),
)
class InventoryViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = InventorySerializer
    permission_classes = [IsInventoryStaff]
    queryset = Inventory.objects.select_related("product", "warehouse").filter(
        product__product_type="raw_material"
    )
    search_fields = ["product__sku", "product__name", "warehouse__code", "warehouse__city"]
    filterset_fields = ["warehouse", "product"]
    ordering_fields = ["current_stock", "updated_at", "reorder_level"]

    def _require_writer(self, user):
        if not user.has_any_role(INVENTORY_WRITERS):
            raise PermissionDenied("Not authorized to modify inventory.")

    @extend_schema(tags=["Inventory"], summary="List immutable raw material inventory transactions", responses={200: InventoryTransactionSerializer(many=True)})
    @action(detail=False, methods=["get"], url_path="transactions")
    def transactions(self, request):
        qs = InventoryTransaction.objects.select_related("product", "warehouse", "performed_by").filter(
            product__product_type="raw_material"
        )
        wh = request.query_params.get("warehouse")
        prod = request.query_params.get("product")
        tx_type = request.query_params.get("transaction_type")
        if wh:
            qs = qs.filter(warehouse_id=wh)
        if prod:
            qs = qs.filter(product_id=prod)
        if tx_type:
            qs = qs.filter(transaction_type=tx_type)
        page = self.paginate_queryset(qs)
        if page is not None:
            return self.get_paginated_response(InventoryTransactionSerializer(page, many=True).data)
        return Response(InventoryTransactionSerializer(qs[:100], many=True).data)

    @extend_schema(tags=["Inventory"], summary="Record stock-in transaction", request=StockMovementSerializer, responses={201: InventoryTransactionSerializer})
    @action(detail=False, methods=["post"], url_path="stock-in")
    def stock_in(self, request):
        self._require_writer(request.user)
        s = StockMovementSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        tx = apply_stock_in(
            product=d["product"],
            warehouse=d["warehouse"],
            quantity=d["quantity"],
            actor=request.user,
            reference_number=d.get("reference_number", ""),
            reason=d.get("reason", ""),
        )
        return Response(InventoryTransactionSerializer(tx).data, status=status.HTTP_201_CREATED)

    @extend_schema(tags=["Inventory"], summary="Record stock-out or damaged stock transaction", request=StockMovementSerializer, responses={201: InventoryTransactionSerializer})
    @action(detail=False, methods=["post"], url_path="stock-out")
    def stock_out(self, request):
        self._require_writer(request.user)
        s = StockMovementSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        tx_type = InventoryTransaction.TransactionType.DAMAGED if d.get("is_damaged") else InventoryTransaction.TransactionType.STOCK_OUT
        tx = apply_stock_out(
            product=d["product"],
            warehouse=d["warehouse"],
            quantity=d["quantity"],
            actor=request.user,
            reference_number=d.get("reference_number", ""),
            reason=d.get("reason", ""),
            tx_type=tx_type,
        )
        return Response(InventoryTransactionSerializer(tx).data, status=status.HTTP_201_CREATED)

    @extend_schema(tags=["Inventory"], summary="Transfer stock atomically between two warehouses", request=StockTransferSerializer, responses={201: dict})
    @action(detail=False, methods=["post"], url_path="transfer")
    def transfer(self, request):
        self._require_writer(request.user)
        s = StockTransferSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        out_tx, in_tx = apply_transfer(
            product=d["product"],
            from_warehouse=d["from_warehouse"],
            to_warehouse=d["to_warehouse"],
            quantity=d["quantity"],
            actor=request.user,
            reason=d.get("reason", ""),
        )
        return Response(
            {
                "reference_number": out_tx.reference_number,
                "transfer_out": InventoryTransactionSerializer(out_tx).data,
                "transfer_in": InventoryTransactionSerializer(in_tx).data,
            },
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(tags=["Inventory"], summary="Adjust stock to audited physical count", request=StockAdjustmentSerializer, responses={201: InventoryTransactionSerializer})
    @action(detail=False, methods=["post"], url_path="adjustment")
    def adjustment(self, request):
        self._require_writer(request.user)
        s = StockAdjustmentSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        tx = apply_adjustment(
            product=d["product"],
            warehouse=d["warehouse"],
            new_stock=d["new_stock"],
            actor=request.user,
            reason=d.get("reason", ""),
        )
        return Response(InventoryTransactionSerializer(tx).data, status=status.HTTP_201_CREATED)

    @extend_schema(tags=["Inventory"], summary="List low-stock and out-of-stock alerts", responses={200: OpenApiTypes.OBJECT})
    @action(detail=False, methods=["get"], url_path="alerts")
    def alerts(self, request):
        items = [i for i in self.get_queryset() if i.stock_status in {"out_of_stock", "critical", "low_stock"}]
        return Response(InventorySerializer(items, many=True).data)

    @extend_schema(tags=["Inventory"], summary="List low-stock products", responses={200: OpenApiTypes.OBJECT})
    @action(detail=False, methods=["get"], url_path="low-stock")
    def low_stock(self, request):
        return self.alerts(request)

    @extend_schema(tags=["Inventory"], summary="Aggregate stock summary per warehouse", responses={200: OpenApiTypes.OBJECT})
    @action(detail=False, methods=["get"], url_path="warehouse-summary")
    def warehouse_summary(self, request):
        summary: dict[str, dict] = {}
        for inv in self.get_queryset():
            key = str(inv.warehouse_id)
            bucket = summary.setdefault(
                key,
                {
                    "warehouse_id": key,
                    "warehouse_code": inv.warehouse.code,
                    "warehouse_name": inv.warehouse.name,
                    "city": inv.warehouse.city,
                    "sku_count": 0,
                    "total_units": 0,
                    "reserved_units": 0,
                    "available_units": 0,
                    "low_stock_count": 0,
                    "valuation_inr": 0.0,
                },
            )
            bucket["sku_count"] += 1
            bucket["total_units"] += inv.current_stock
            bucket["reserved_units"] += inv.reserved_stock
            bucket["available_units"] += inv.available_stock
            if inv.stock_status in {"out_of_stock", "critical", "low_stock"}:
                bucket["low_stock_count"] += 1
            bucket["valuation_inr"] += float(inv.current_stock * inv.product.cost_price_inr)
        result = []
        for b in summary.values():
            b["valuation_display"] = format_inr(b["valuation_inr"])
            b["valuation_inr"] = round(b["valuation_inr"], 2)
            result.append(b)
        return Response(result)
