from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from audit.models import AuditLog
from audit.services import log_audit_event
from inventory.services import apply_stock_in
from suppliers.models import SupplierDelivery
from users.constants import (
    ROLE_OPERATIONS_ADMIN,
    ROLE_PROCUREMENT_MANAGER,
    ROLE_SUPER_ADMIN,
    ROLE_WAREHOUSE_MANAGER,
    STAFF_ROLE_CODES,
)

from .models import PurchaseOrder, PurchaseOrderItem
from .serializers import POCreateSerializer, POReceiveSerializer, PurchaseOrderSerializer

PO_CREATORS = (ROLE_SUPER_ADMIN, ROLE_OPERATIONS_ADMIN, ROLE_PROCUREMENT_MANAGER)
PO_APPROVERS = (ROLE_SUPER_ADMIN, ROLE_OPERATIONS_ADMIN, ROLE_PROCUREMENT_MANAGER)
PO_RECEIVERS = (ROLE_SUPER_ADMIN, ROLE_OPERATIONS_ADMIN, ROLE_WAREHOUSE_MANAGER, ROLE_PROCUREMENT_MANAGER)


class IsProcurementStaff(permissions.BasePermission):
    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated and request.user.has_any_role(STAFF_ROLE_CODES))


@extend_schema_view(
    list=extend_schema(tags=["Procurement"], summary="List purchase orders in INR"),
    retrieve=extend_schema(tags=["Procurement"], summary="Retrieve purchase order details"),
    create=extend_schema(tags=["Procurement"], summary="Create purchase order"),
)
class PurchaseOrderViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = PurchaseOrderSerializer
    permission_classes = [IsProcurementStaff]
    search_fields = ["po_number", "supplier__name", "destination_warehouse__code"]
    filterset_fields = ["status", "supplier", "destination_warehouse"]
    ordering_fields = ["order_date", "expected_delivery_date", "total_inr", "status"]

    def get_queryset(self):
        return PurchaseOrder.objects.select_related(
            "supplier", "destination_warehouse", "created_by", "approved_by"
        ).prefetch_related("items__product")

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        if not request.user.has_any_role(PO_CREATORS):
            raise PermissionDenied("Only Procurement Managers or Administrators can create purchase orders.")
        s = POCreateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data

        subtotal = Decimal("0.00")
        total_tax = Decimal("0.00")
        prepared = []
        for entry in d["items"]:
            product = entry["product"]
            qty = entry["ordered_quantity"]
            unit_cost = (entry.get("unit_cost_inr") or product.cost_price_inr or product.selling_price_inr).quantize(Decimal("0.01"))
            line_sub = (unit_cost * qty).quantize(Decimal("0.01"))
            tax = (line_sub * product.gst_rate / Decimal("100")).quantize(Decimal("0.01"))
            subtotal += line_sub
            total_tax += tax
            prepared.append((product, qty, unit_cost, product.gst_rate, tax, line_sub + tax))

        po = PurchaseOrder.objects.create(
            supplier=d["supplier"],
            destination_warehouse=d["destination_warehouse"],
            expected_delivery_date=d["expected_delivery_date"],
            created_by=request.user,
            status=PurchaseOrder.Status.DRAFT,
            subtotal_inr=subtotal,
            tax_inr=total_tax,
            total_inr=subtotal + total_tax,
            notes=d.get("notes", ""),
        )
        for product, qty, unit_cost, gst_rate, tax, line_total in prepared:
            PurchaseOrderItem.objects.create(
                purchase_order=po,
                product=product,
                ordered_quantity=qty,
                unit_cost_inr=unit_cost,
                gst_rate=gst_rate,
                tax_inr=tax,
                line_total_inr=line_total,
            )

        log_audit_event(
            action="po.created",
            category=AuditLog.Category.PROCUREMENT,
            actor=request.user,
            resource_type="PurchaseOrder",
            resource_id=po.id,
            summary=f"Created PO {po.po_number} for {po.supplier.name} (₹{po.total_inr})",
            request=request,
        )
        return Response(PurchaseOrderSerializer(po).data, status=status.HTTP_201_CREATED)

    @extend_schema(tags=["Procurement"], summary="Approve a draft or submitted purchase order", responses={200: PurchaseOrderSerializer})
    @action(detail=True, methods=["post"], url_path="approve")
    @transaction.atomic
    def approve(self, request, pk=None):
        if not request.user.has_any_role(PO_APPROVERS):
            raise PermissionDenied("Not authorized to approve purchase orders.")
        po = self.get_object()
        if po.status not in {PurchaseOrder.Status.DRAFT, PurchaseOrder.Status.SUBMITTED}:
            raise ValidationError(f"Cannot approve PO in status '{po.status}'.")
        po.status = PurchaseOrder.Status.APPROVED
        po.approved_by = request.user
        po.save(update_fields=["status", "approved_by", "updated_at"])
        log_audit_event(
            action="po.approved",
            category=AuditLog.Category.PROCUREMENT,
            actor=request.user,
            resource_type="PurchaseOrder",
            resource_id=po.id,
            summary=f"Approved PO {po.po_number}",
            request=request,
        )
        return Response(PurchaseOrderSerializer(po).data)

    @extend_schema(tags=["Procurement"], summary="Receive PO goods atomically into warehouse inventory", request=POReceiveSerializer, responses={200: PurchaseOrderSerializer})
    @action(detail=True, methods=["post"], url_path="receive")
    @transaction.atomic
    def receive(self, request, pk=None):
        if not request.user.has_any_role(PO_RECEIVERS):
            raise PermissionDenied("Not authorized to receive goods.")
        po = PurchaseOrder.objects.select_for_update().get(pk=pk)
        if po.status not in {
            PurchaseOrder.Status.APPROVED,
            PurchaseOrder.Status.ORDERED,
            PurchaseOrder.Status.PARTIALLY_RECEIVED,
        }:
            raise ValidationError(f"PO in status '{po.status}' cannot receive goods.")

        s = POReceiveSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        actual_date = d.get("actual_delivery_date") or timezone.localdate()

        items_map = {str(it.id): it for it in po.items.select_for_update().select_related("product")}
        total_ordered_batch = 0
        total_received_batch = 0
        total_accepted_batch = 0
        total_rejected_batch = 0

        for entry in d["items"]:
            it = items_map.get(str(entry["item_id"]))
            if not it:
                raise ValidationError(f"Purchase order item {entry['item_id']} not found on {po.po_number}.")
            recv_qty = entry["received_quantity"]
            rej_qty = entry.get("rejected_quantity", 0)
            if rej_qty > recv_qty:
                raise ValidationError(f"Rejected quantity ({rej_qty}) cannot exceed received quantity ({recv_qty}).")
            if recv_qty > it.outstanding_quantity:
                raise ValidationError(
                    f"Cannot receive {recv_qty} of {it.product.sku}; only {it.outstanding_quantity} outstanding."
                )

            accepted_qty = recv_qty - rej_qty
            it.received_quantity += recv_qty
            it.save(update_fields=["received_quantity"])

            if accepted_qty > 0:
                apply_stock_in(
                    product=it.product,
                    warehouse=po.destination_warehouse,
                    quantity=accepted_qty,
                    actor=request.user,
                    reference_number=po.po_number,
                    related_po_id=str(po.id),
                    reason=f"Goods received from {po.supplier.name} via {po.po_number}",
                )

            total_ordered_batch += it.ordered_quantity
            total_received_batch += recv_qty
            total_accepted_batch += accepted_qty
            total_rejected_batch += rej_qty

        # Record supplier delivery for transparent historical scorecard
        SupplierDelivery.objects.create(
            supplier=po.supplier,
            purchase_order_ref=po.po_number,
            expected_delivery_date=po.expected_delivery_date,
            actual_delivery_date=actual_date,
            ordered_quantity=total_ordered_batch,
            received_quantity=total_received_batch,
            accepted_quantity=total_accepted_batch,
            rejected_quantity=total_rejected_batch,
            quality_notes=d.get("quality_notes", ""),
        )

        # Update PO status based on remaining outstanding units
        all_items = list(po.items.all())
        if all(i.outstanding_quantity == 0 for i in all_items):
            po.status = PurchaseOrder.Status.RECEIVED
        else:
            po.status = PurchaseOrder.Status.PARTIALLY_RECEIVED
        po.save(update_fields=["status", "updated_at"])

        log_audit_event(
            action="po.received",
            category=AuditLog.Category.PROCUREMENT,
            actor=request.user,
            resource_type="PurchaseOrder",
            resource_id=po.id,
            summary=f"Received {total_accepted_batch} accepted / {total_rejected_batch} rejected units on {po.po_number}",
            request=request,
        )
        return Response(PurchaseOrderSerializer(po).data)

    @extend_schema(tags=["Procurement"], summary="Cancel an eligible purchase order", responses={200: PurchaseOrderSerializer})
    @action(detail=True, methods=["post"], url_path="cancel")
    @transaction.atomic
    def cancel(self, request, pk=None):
        if not request.user.has_any_role(PO_APPROVERS):
            raise PermissionDenied("Not authorized to cancel purchase orders.")
        po = self.get_object()
        if po.status in {PurchaseOrder.Status.RECEIVED, PurchaseOrder.Status.PARTIALLY_RECEIVED, PurchaseOrder.Status.CANCELLED}:
            raise ValidationError(f"PO in status '{po.status}' cannot be cancelled.")
        po.status = PurchaseOrder.Status.CANCELLED
        po.save(update_fields=["status", "updated_at"])
        log_audit_event(
            action="po.cancelled",
            category=AuditLog.Category.PROCUREMENT,
            actor=request.user,
            resource_type="PurchaseOrder",
            resource_id=po.id,
            summary=f"Cancelled PO {po.po_number}",
            request=request,
        )
        return Response(PurchaseOrderSerializer(po).data)
