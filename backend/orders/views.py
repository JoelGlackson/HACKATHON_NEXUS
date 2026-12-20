from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from audit.models import AuditLog
from audit.services import log_audit_event
from customers.views import get_or_create_customer_profile
from users.constants import STAFF_ROLE_CODES

from .models import Order, OrderItem, OrderStatusEvent
from .serializers import (
    OrderCancelSerializer,
    OrderCreateSerializer,
    OrderSerializer,
    OrderStatusEventSerializer,
    OrderStatusUpdateSerializer,
    calculate_item_amounts,
)


def _try_reserve_inventory(order: Order, actor) -> None:
    """Hook invoked once inventory app is active (Stage 3)."""
    try:
        from inventory.services import reserve_stock_for_order

        reserve_stock_for_order(order, actor)
    except ImportError:
        return


def _try_release_inventory(order: Order, actor) -> None:
    try:
        from inventory.services import release_stock_for_order

        release_stock_for_order(order, actor)
    except ImportError:
        return


def _try_notify(recipient, title: str, message: str, category: str, severity: str, obj_type: str, obj_id):
    try:
        from notifications.services import create_notification

        create_notification(
            recipient=recipient,
            title=title,
            message=message,
            category=category,
            severity=severity,
            related_object_type=obj_type,
            related_object_id=obj_id,
        )
    except ImportError:
        return


@extend_schema_view(
    list=extend_schema(tags=["Orders"], summary="List orders (isolated per customer)"),
    retrieve=extend_schema(tags=["Orders"], summary="Retrieve order details and timeline"),
    create=extend_schema(tags=["Orders"], summary="Create order with server-side INR totals"),
)
class OrderViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]
    search_fields = ["order_number", "customer__customer_code", "customer__user__full_name", "city", "pin_code"]
    filterset_fields = ["status", "state", "city"]
    ordering_fields = ["order_date", "total_inr", "status"]
    ordering = ["-order_date"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Order.objects.none()
        user = self.request.user
        qs = Order.objects.select_related("customer__user", "created_by").prefetch_related(
            "items__product", "timeline__changed_by"
        )
        if user.has_any_role(STAFF_ROLE_CODES):
            return qs
        return qs.filter(customer__user=user)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        is_staff = request.user.has_any_role(STAFF_ROLE_CODES)
        if data.get("customer") and is_staff:
            customer = data["customer"]
        else:
            customer = get_or_create_customer_profile(request.user)

        subtotal = Decimal("0.00")
        total_tax = Decimal("0.00")
        prepared_items = []
        for entry in data["items"]:
            product = entry["product"]
            qty = entry["quantity"]
            unit_price, item_tax, line_total = calculate_item_amounts(product, qty)
            subtotal += (unit_price * qty).quantize(Decimal("0.01"))
            total_tax += item_tax
            prepared_items.append((product, qty, unit_price, item_tax, line_total))

        order = Order.objects.create(
            customer=customer,
            created_by=request.user,
            contact_phone=data.get("contact_phone") or customer.phone or request.user.phone,
            address_line1=data.get("address_line1") or customer.address_line1,
            address_line2=data.get("address_line2") or customer.address_line2,
            locality=data.get("locality") or customer.locality,
            city=data.get("city") or customer.city or "Bengaluru",
            district=data.get("district") or customer.district or "",
            state=data.get("state") or customer.state or "Karnataka",
            pin_code=data.get("pin_code") or customer.pin_code or "",
            country=data.get("country") or customer.country or "India",
            expected_delivery_date=data.get("expected_delivery_date") or (timezone.localdate() + timedelta(days=4)),
            notes=data.get("notes", ""),
            subtotal_inr=subtotal,
            tax_inr=total_tax,
            total_inr=subtotal + total_tax,
        )

        for product, qty, unit_price, item_tax, line_total in prepared_items:
            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=qty,
                unit_price_inr=unit_price,
                gst_rate=product.gst_rate,
                tax_inr=item_tax,
                line_total_inr=line_total,
            )

        OrderStatusEvent.objects.create(
            order=order,
            previous_status="",
            new_status=Order.Status.PENDING,
            note="Order placed successfully.",
            changed_by=request.user,
        )

        _try_reserve_inventory(order, request.user)

        log_audit_event(
            action="order.created",
            category=AuditLog.Category.ORDER,
            actor=request.user,
            resource_type="Order",
            resource_id=order.id,
            summary=f"Created order {order.order_number} (₹{order.total_inr})",
            metadata={"order_number": order.order_number, "total_inr": str(order.total_inr), "items": len(prepared_items)},
            request=request,
        )
        _try_notify(
            customer.user,
            f"Order Confirmed: {order.order_number}",
            f"Your order {order.order_number} totaling ₹{order.total_inr} has been received.",
            "orders",
            "info",
            "Order",
            order.id,
        )
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)

    @extend_schema(
        tags=["Orders"],
        summary="Update order status following validated lifecycle transitions",
        request=OrderStatusUpdateSerializer,
        responses={200: OrderSerializer},
    )
    @action(detail=True, methods=["patch", "post"], url_path="status")
    @transaction.atomic
    def update_status(self, request, pk=None):
        if not request.user.has_any_role(STAFF_ROLE_CODES):
            raise PermissionDenied("Only authorized staff may transition order statuses.")
        order = self.get_object()
        serializer = OrderStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        next_status = serializer.validated_data["status"]
        note = serializer.validated_data.get("note", "")

        if next_status == order.status:
            return Response(OrderSerializer(order).data)
        if not order.can_transition_to(next_status):
            return Response(
                {
                    "error": {
                        "code": "invalid_transition",
                        "message": f"Cannot transition order from '{order.status}' to '{next_status}'.",
                        "details": {"allowed": sorted(Order.VALID_TRANSITIONS.get(order.status, set()))},
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        prev = order.status
        order.status = next_status
        order.save(update_fields=["status", "updated_at"])
        OrderStatusEvent.objects.create(
            order=order,
            previous_status=prev,
            new_status=next_status,
            note=note or f"Status updated to {next_status}.",
            changed_by=request.user,
        )

        if next_status == Order.Status.CANCELLED and order.inventory_reserved:
            _try_release_inventory(order, request.user)

        log_audit_event(
            action="order.status_updated",
            category=AuditLog.Category.ORDER,
            actor=request.user,
            resource_type="Order",
            resource_id=order.id,
            summary=f"Order {order.order_number}: {prev} -> {next_status}",
            metadata={"previous": prev, "new": next_status, "note": note},
            request=request,
        )
        return Response(OrderSerializer(order).data)

    @extend_schema(
        tags=["Orders"],
        summary="Cancel an eligible order",
        request=OrderCancelSerializer,
        responses={200: OrderSerializer},
    )
    @action(detail=True, methods=["post"], url_path="cancel")
    @transaction.atomic
    def cancel(self, request, pk=None):
        order = self.get_object()
        if order.status not in Order.CANCELLABLE_STATUSES:
            return Response(
                {
                    "error": {
                        "code": "cannot_cancel",
                        "message": f"Order in status '{order.status}' can no longer be cancelled.",
                        "details": None,
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = OrderCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reason = serializer.validated_data.get("reason", "Cancelled by user.")

        prev = order.status
        order.status = Order.Status.CANCELLED
        order.cancellation_reason = reason[:255]
        order.save(update_fields=["status", "cancellation_reason", "updated_at"])

        OrderStatusEvent.objects.create(
            order=order,
            previous_status=prev,
            new_status=Order.Status.CANCELLED,
            note=f"Cancelled: {reason}",
            changed_by=request.user,
        )
        if order.inventory_reserved:
            _try_release_inventory(order, request.user)

        log_audit_event(
            action="order.cancelled",
            category=AuditLog.Category.ORDER,
            actor=request.user,
            resource_type="Order",
            resource_id=order.id,
            summary=f"Cancelled order {order.order_number}",
            metadata={"reason": reason},
            request=request,
        )
        return Response(OrderSerializer(order).data)

    @extend_schema(
        tags=["Orders"],
        summary="Retrieve order lifecycle timeline",
        responses={200: OrderStatusEventSerializer(many=True)},
    )
    @action(detail=True, methods=["get"], url_path="timeline")
    def timeline(self, request, pk=None):
        order = self.get_object()
        return Response(OrderStatusEventSerializer(order.timeline.all(), many=True).data)
