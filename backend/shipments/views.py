from math import atan2, cos, radians, sin, sqrt

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.models import AuditLog
from audit.services import log_audit_event
from orders.models import Order, OrderStatusEvent
from users.constants import (
    ROLE_EMPLOYEE,
    ROLE_LOGISTICS_MANAGER,
    ROLE_OPERATIONS_ADMIN,
    ROLE_SUPER_ADMIN,
    STAFF_ROLE_CODES,
)

from .gps import get_gps_provider, is_within_india_bounds
from .models import Shipment, ShipmentEvent, ShipmentLocationLog
from .serializers import (
    GPSUpdateSerializer,
    PublicTrackingSerializer,
    ShipmentAssignSerializer,
    ShipmentConfirmDeliverySerializer,
    ShipmentDelaySerializer,
    ShipmentEventSerializer,
    ShipmentEventWriteSerializer,
    ShipmentLocationLogSerializer,
    ShipmentSerializer,
)

User = get_user_model()
LOGISTICS_MANAGERS = (ROLE_SUPER_ADMIN, ROLE_OPERATIONS_ADMIN, ROLE_LOGISTICS_MANAGER)
SHIPMENT_UPDATERS = (*LOGISTICS_MANAGERS, ROLE_EMPLOYEE)


def haversine_km(lat1, lng1, lat2, lng2) -> float | None:
    if None in (lat1, lng1, lat2, lng2):
        return None
    r = 6371.0
    dlat = radians(float(lat2) - float(lat1))
    dlng = radians(float(lng2) - float(lng1))
    a = sin(dlat / 2) ** 2 + cos(radians(float(lat1))) * cos(radians(float(lat2))) * sin(dlng / 2) ** 2
    return round(r * 2 * atan2(sqrt(a), sqrt(1 - a)), 2)


def _broadcast_shipment_update(shipment: Shipment, event: ShipmentEvent | None = None):
    from django.conf import settings

    if not getattr(settings, "ENABLE_CHANNEL_BROADCASTS", False):
        return
    try:
        layer = get_channel_layer()
        if not layer:
            return
        async_to_sync(layer.group_send)(
            f"shipment_{shipment.tracking_id}",
            {
                "type": "shipment_update",
                "payload": {
                    "tracking_id": shipment.tracking_id,
                    "status": shipment.status,
                    "current_location_name": shipment.current_location_name,
                    "current_lat": float(shipment.current_lat) if shipment.current_lat is not None else None,
                    "current_lng": float(shipment.current_lng) if shipment.current_lng is not None else None,
                    "delay_reason": shipment.delay_reason,
                    "event_description": event.description if event else "",
                },
            },
        )
    except Exception:
        # WebSocket broadcast failure must never roll back DB state
        return


@extend_schema_view(
    list=extend_schema(tags=["Shipments"], summary="List shipments (customer isolated)"),
    retrieve=extend_schema(tags=["Shipments"], summary="Retrieve shipment details"),
    create=extend_schema(tags=["Shipments"], summary="Create shipment"),
    partial_update=extend_schema(tags=["Shipments"], summary="Update shipment metadata"),
)
class ShipmentViewSet(viewsets.ModelViewSet):
    serializer_class = ShipmentSerializer
    permission_classes = [permissions.IsAuthenticated]
    search_fields = ["tracking_id", "city", "state", "vehicle_number", "order__order_number", "customer__company_name"]
    filterset_fields = ["status", "priority", "origin_warehouse", "state", "is_simulated_tracking"]
    ordering_fields = ["created_at", "expected_delivery_date", "status", "priority"]
    ordering = ["-created_at"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Shipment.objects.none()
        user = self.request.user
        qs = Shipment.objects.select_related(
            "order", "customer__user", "origin_warehouse", "assigned_to"
        ).prefetch_related("events__updated_by")
        if user.has_any_role(STAFF_ROLE_CODES):
            return qs
        return qs.filter(customer__user=user)

    @transaction.atomic
    def perform_create(self, serializer):
        if not self.request.user.has_any_role(LOGISTICS_MANAGERS):
            raise PermissionDenied("Only Logistics Managers or Administrators can create shipments.")
        shipment = serializer.save()
        if shipment.estimated_distance_km is None:
            dist = haversine_km(shipment.origin_lat, shipment.origin_lng, shipment.dest_lat, shipment.dest_lng)
            if dist is not None:
                shipment.estimated_distance_km = dist
                shipment.save(update_fields=["estimated_distance_km"])

        ev = ShipmentEvent.objects.create(
            shipment=shipment,
            previous_status="",
            new_status=shipment.status,
            location=shipment.current_location_name or shipment.origin_warehouse.city,
            latitude=shipment.current_lat,
            longitude=shipment.current_lng,
            description=f"Shipment {shipment.tracking_id} created at {shipment.origin_warehouse.name}.",
            updated_by=self.request.user,
        )
        log_audit_event(
            action="shipment.created",
            category=AuditLog.Category.SHIPMENT,
            actor=self.request.user,
            resource_type="Shipment",
            resource_id=shipment.id,
            summary=f"Created shipment {shipment.tracking_id} ({shipment.origin_warehouse.city} -> {shipment.city})",
            request=self.request,
        )
        _broadcast_shipment_update(shipment, ev)

    @extend_schema(tags=["Shipments"], summary="Get tracking details for an authorized shipment", responses={200: ShipmentSerializer})
    @action(detail=True, methods=["get"], url_path="tracking")
    def tracking(self, request, pk=None):
        shipment = self.get_object()
        return Response(ShipmentSerializer(shipment).data)

    @extend_schema(
        tags=["Shipments"],
        summary="Append a shipment tracking event and update status/location",
        request=ShipmentEventWriteSerializer,
        responses={201: ShipmentEventSerializer},
    )
    @action(detail=True, methods=["get", "post"], url_path="events")
    @transaction.atomic
    def events(self, request, pk=None):
        shipment = self.get_object()
        if request.method == "GET":
            return Response(ShipmentEventSerializer(shipment.events.all(), many=True).data)

        if not request.user.has_any_role(SHIPMENT_UPDATERS):
            raise PermissionDenied("Not authorized to update shipment events.")
        serializer = ShipmentEventWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        prev = shipment.status
        shipment.status = d["new_status"]
        if d.get("location"):
            shipment.current_location_name = d["location"]
        if d.get("latitude") is not None:
            shipment.current_lat = d["latitude"]
        if d.get("longitude") is not None:
            shipment.current_lng = d["longitude"]
        if d["new_status"] == Shipment.Status.DISPATCHED and not shipment.dispatched_at:
            shipment.dispatched_at = timezone.now()
            if shipment.order and shipment.order.status == Order.Status.PACKED:
                shipment.order.status = Order.Status.DISPATCHED
                shipment.order.save(update_fields=["status", "updated_at"])
                OrderStatusEvent.objects.create(
                    order=shipment.order,
                    previous_status=Order.Status.PACKED,
                    new_status=Order.Status.DISPATCHED,
                    note=f"Dispatched via {shipment.tracking_id}.",
                    changed_by=request.user,
                )
        shipment.save()

        ev = ShipmentEvent.objects.create(
            shipment=shipment,
            previous_status=prev,
            new_status=d["new_status"],
            location=d.get("location") or shipment.current_location_name,
            latitude=d.get("latitude") if d.get("latitude") is not None else shipment.current_lat,
            longitude=d.get("longitude") if d.get("longitude") is not None else shipment.current_lng,
            description=d["description"],
            updated_by=request.user,
        )
        log_audit_event(
            action="shipment.event_added",
            category=AuditLog.Category.SHIPMENT,
            actor=request.user,
            resource_type="Shipment",
            resource_id=shipment.id,
            summary=f"{shipment.tracking_id}: {prev} -> {d['new_status']}",
            request=request,
        )
        _broadcast_shipment_update(shipment, ev)
        return Response(ShipmentEventSerializer(ev).data, status=status.HTTP_201_CREATED)

    @extend_schema(
        tags=["Shipments"],
        summary="Assign a delivery employee and vehicle to a shipment",
        request=ShipmentAssignSerializer,
        responses={200: ShipmentSerializer},
    )
    @action(detail=True, methods=["post"], url_path="assign")
    @transaction.atomic
    def assign(self, request, pk=None):
        if not request.user.has_any_role(LOGISTICS_MANAGERS):
            raise PermissionDenied("Only Logistics Managers or Admins may assign deliveries.")
        shipment = self.get_object()
        serializer = ShipmentAssignSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        assignee = User.objects.filter(id=serializer.validated_data["assigned_to"], is_active=True).first()
        if not assignee:
            return Response(
                {"error": {"code": "not_found", "message": "Assigned employee not found.", "details": None}},
                status=status.HTTP_404_NOT_FOUND,
            )
        shipment.assigned_to = assignee
        if serializer.validated_data.get("vehicle_number"):
            shipment.vehicle_number = serializer.validated_data["vehicle_number"]
        shipment.save(update_fields=["assigned_to", "vehicle_number", "updated_at"])

        ev = ShipmentEvent.objects.create(
            shipment=shipment,
            previous_status=shipment.status,
            new_status=shipment.status,
            location=shipment.current_location_name,
            description=f"Assigned to {assignee.full_name}" + (f" ({shipment.vehicle_number})" if shipment.vehicle_number else "."),
            updated_by=request.user,
        )
        log_audit_event(
            action="shipment.assigned",
            category=AuditLog.Category.SHIPMENT,
            actor=request.user,
            resource_type="Shipment",
            resource_id=shipment.id,
            summary=f"Assigned {shipment.tracking_id} to {assignee.email}",
            request=request,
        )
        _broadcast_shipment_update(shipment, ev)
        return Response(ShipmentSerializer(shipment).data)

    @extend_schema(
        tags=["Shipments"],
        summary="Report a shipment delay and optional revised ETA",
        request=ShipmentDelaySerializer,
        responses={200: ShipmentSerializer},
    )
    @action(detail=True, methods=["post"], url_path="report-delay")
    @transaction.atomic
    def report_delay(self, request, pk=None):
        if not request.user.has_any_role(SHIPMENT_UPDATERS):
            raise PermissionDenied("Not authorized to report shipment delays.")
        shipment = self.get_object()
        serializer = ShipmentDelaySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        prev = shipment.status
        shipment.status = Shipment.Status.DELAYED
        shipment.delay_reason = d["delay_reason"]
        if d.get("expected_delivery_date"):
            shipment.expected_delivery_date = d["expected_delivery_date"]
        if d.get("location"):
            shipment.current_location_name = d["location"]
        shipment.save()

        ev = ShipmentEvent.objects.create(
            shipment=shipment,
            previous_status=prev,
            new_status=Shipment.Status.DELAYED,
            location=shipment.current_location_name,
            description=f"Delay reported: {d['delay_reason']}",
            updated_by=request.user,
        )
        log_audit_event(
            action="shipment.delayed",
            category=AuditLog.Category.SHIPMENT,
            actor=request.user,
            resource_type="Shipment",
            resource_id=shipment.id,
            summary=f"Delayed {shipment.tracking_id}: {d['delay_reason']}",
            request=request,
        )
        _broadcast_shipment_update(shipment, ev)
        return Response(ShipmentSerializer(shipment).data)

    @extend_schema(
        tags=["Shipments"],
        summary="Confirm shipment delivery and sync related order",
        request=ShipmentConfirmDeliverySerializer,
        responses={200: ShipmentSerializer},
    )
    @action(detail=True, methods=["post"], url_path="confirm-delivery")
    @transaction.atomic
    def confirm_delivery(self, request, pk=None):
        if not request.user.has_any_role(SHIPMENT_UPDATERS):
            raise PermissionDenied("Not authorized to confirm deliveries.")
        shipment = self.get_object()
        serializer = ShipmentConfirmDeliverySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        prev = shipment.status
        shipment.status = Shipment.Status.DELIVERED
        shipment.actual_delivery_date = timezone.now()
        shipment.current_location_name = d.get("location") or f"{shipment.city}, {shipment.state}"
        shipment.current_lat = shipment.dest_lat
        shipment.current_lng = shipment.dest_lng
        if d.get("delivery_notes"):
            shipment.delivery_notes = d["delivery_notes"]
        shipment.save()

        if shipment.order and shipment.order.status != Order.Status.DELIVERED:
            prev_ord = shipment.order.status
            shipment.order.status = Order.Status.DELIVERED
            shipment.order.save(update_fields=["status", "updated_at"])
            OrderStatusEvent.objects.create(
                order=shipment.order,
                previous_status=prev_ord,
                new_status=Order.Status.DELIVERED,
                note=f"Delivery confirmed via {shipment.tracking_id}.",
                changed_by=request.user,
            )

        ev = ShipmentEvent.objects.create(
            shipment=shipment,
            previous_status=prev,
            new_status=Shipment.Status.DELIVERED,
            location=shipment.current_location_name,
            latitude=shipment.current_lat,
            longitude=shipment.current_lng,
            description=d.get("delivery_notes") or "Delivered and confirmed.",
            updated_by=request.user,
        )
        log_audit_event(
            action="shipment.delivered",
            category=AuditLog.Category.SHIPMENT,
            actor=request.user,
            resource_type="Shipment",
            resource_id=shipment.id,
            summary=f"Delivered shipment {shipment.tracking_id}",
            request=request,
        )
        _broadcast_shipment_update(shipment, ev)
        return Response(ShipmentSerializer(shipment).data)

    @extend_schema(
        tags=["Shipments"],
        summary="Submit authenticated GPS coordinate fix for a shipment",
        request=GPSUpdateSerializer,
        responses={201: ShipmentLocationLogSerializer},
    )
    @action(detail=True, methods=["post"], url_path="gps-update")
    @transaction.atomic
    def gps_update(self, request, pk=None):
        shipment = self.get_object()
        is_mgr = request.user.has_any_role(LOGISTICS_MANAGERS)
        is_assigned_driver = shipment.assigned_to_id == request.user.id
        if not (is_mgr or is_assigned_driver):
            raise PermissionDenied("Only the assigned delivery personnel or Logistics Managers may submit GPS updates.")

        serializer = GPSUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        fix = get_gps_provider().normalize_fix(serializer.validated_data)

        log_entry = ShipmentLocationLog.objects.create(
            shipment=shipment,
            latitude=fix.latitude,
            longitude=fix.longitude,
            speed_kmh=fix.speed_kmh,
            heading=fix.heading,
            accuracy_m=fix.accuracy_m,
            location_name=fix.location_name,
            source=fix.source,
            submitted_by=request.user,
            recorded_at=fix.recorded_at,
        )

        shipment.current_lat = fix.latitude
        shipment.current_lng = fix.longitude
        shipment.last_location_at = fix.recorded_at
        shipment.is_simulated_tracking = fix.source == ShipmentLocationLog.Source.SIMULATED
        if fix.location_name:
            shipment.current_location_name = fix.location_name
        shipment.save(
            update_fields=[
                "current_lat",
                "current_lng",
                "last_location_at",
                "is_simulated_tracking",
                "current_location_name",
                "updated_at",
            ]
        )

        _broadcast_shipment_update(shipment, None)
        data = ShipmentLocationLogSerializer(log_entry).data
        data["outside_india_warning"] = not is_within_india_bounds(fix.latitude, fix.longitude)
        return Response(data, status=status.HTTP_201_CREATED)

    @extend_schema(
        tags=["Shipments"],
        summary="Retrieve GPS location breadcrumb history for an authorized shipment",
        responses={200: ShipmentLocationLogSerializer(many=True)},
    )
    @action(detail=True, methods=["get"], url_path="location-history")
    def location_history(self, request, pk=None):
        shipment = self.get_object()
        logs = shipment.location_logs.all()[:200]
        return Response(ShipmentLocationLogSerializer(logs, many=True).data)


class PublicTrackingView(APIView):
    """Public non-PII tracking endpoint by tracking_id."""

    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=["Shipments"],
        summary="Public safe shipment tracking lookup (no PII)",
        responses={200: PublicTrackingSerializer},
    )
    def get(self, request, tracking_id: str):
        shipment = (
            Shipment.objects.select_related("origin_warehouse")
            .prefetch_related("events")
            .filter(tracking_id__iexact=tracking_id.strip())
            .first()
        )
        if not shipment:
            return Response(
                {"error": {"code": "not_found", "message": "No shipment found with that tracking ID.", "details": None}},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(PublicTrackingSerializer(shipment).data)
