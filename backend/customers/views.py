from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from audit.models import AuditLog
from audit.services import log_audit_event
from users.constants import ADMIN_ROLE_CODES, STAFF_ROLE_CODES

from .models import CustomerProfile, SupportTicket
from .serializers import CustomerProfileSerializer, SupportTicketSerializer


def get_or_create_customer_profile(user) -> CustomerProfile:
    profile, _ = CustomerProfile.objects.get_or_create(
        user=user,
        defaults={
            "phone": user.phone or "",
            "company_name": user.company_name or "",
        },
    )
    return profile


@extend_schema_view(
    list=extend_schema(tags=["Customers"], summary="List customer profiles"),
    retrieve=extend_schema(tags=["Customers"], summary="Retrieve customer profile"),
    create=extend_schema(tags=["Customers"], summary="Create customer profile"),
    partial_update=extend_schema(tags=["Customers"], summary="Update customer profile"),
)
class CustomerProfileViewSet(viewsets.ModelViewSet):
    serializer_class = CustomerProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    search_fields = ["customer_code", "company_name", "user__full_name", "user__email", "city", "pin_code"]
    filterset_fields = ["state", "city", "is_active"]
    ordering_fields = ["created_at", "customer_code", "city"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return CustomerProfile.objects.none()
        user = self.request.user
        qs = CustomerProfile.objects.select_related("user")
        if user.has_any_role(STAFF_ROLE_CODES):
            return qs
        return qs.filter(user=user)

    def perform_create(self, serializer):
        profile = serializer.save()
        log_audit_event(
            action="customer.created",
            category=AuditLog.Category.USER,
            actor=self.request.user,
            resource_type="CustomerProfile",
            resource_id=profile.id,
            summary=f"Created customer profile {profile.customer_code}",
            request=self.request,
        )

    @extend_schema(tags=["Customers"], summary="Get or update the authenticated customer's profile")
    @action(detail=False, methods=["get", "patch"], url_path="me")
    def me(self, request):
        profile = get_or_create_customer_profile(request.user)
        if request.method == "PATCH":
            serializer = self.get_serializer(profile, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            log_audit_event(
                action="customer.profile_updated",
                category=AuditLog.Category.USER,
                actor=request.user,
                resource_type="CustomerProfile",
                resource_id=profile.id,
                summary=f"Updated own customer profile {profile.customer_code}",
                request=request,
            )
            return Response(serializer.data)
        return Response(self.get_serializer(profile).data)


@extend_schema_view(
    list=extend_schema(tags=["Support"], summary="List support tickets"),
    retrieve=extend_schema(tags=["Support"], summary="Retrieve support ticket"),
    create=extend_schema(tags=["Support"], summary="Create support ticket"),
    partial_update=extend_schema(tags=["Support"], summary="Update support ticket"),
)
class SupportTicketViewSet(viewsets.ModelViewSet):
    serializer_class = SupportTicketSerializer
    permission_classes = [permissions.IsAuthenticated]
    search_fields = ["ticket_number", "subject", "customer__customer_code", "customer__user__full_name"]
    filterset_fields = ["status", "priority"]
    ordering_fields = ["created_at", "priority", "status"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return SupportTicket.objects.none()
        user = self.request.user
        qs = SupportTicket.objects.select_related("customer__user", "assigned_to")
        if user.has_any_role(STAFF_ROLE_CODES):
            return qs
        return qs.filter(customer__user=user)

    def perform_create(self, serializer):
        customer = get_or_create_customer_profile(self.request.user)
        ticket = serializer.save(customer=customer)
        log_audit_event(
            action="support.ticket_created",
            category=AuditLog.Category.ORDER,
            actor=self.request.user,
            resource_type="SupportTicket",
            resource_id=ticket.id,
            summary=f"Created support ticket {ticket.ticket_number}: {ticket.subject}",
            request=self.request,
        )

    def perform_update(self, serializer):
        user = self.request.user
        # Customers may not self-assign or close as resolved without staff
        if not user.has_any_role(STAFF_ROLE_CODES):
            serializer.validated_data.pop("assigned_to", None)
            serializer.validated_data.pop("resolution_notes", None)
        ticket = serializer.save()
        if user.has_any_role(ADMIN_ROLE_CODES) or user.has_any_role(STAFF_ROLE_CODES):
            log_audit_event(
                action="support.ticket_updated",
                category=AuditLog.Category.ORDER,
                actor=user,
                resource_type="SupportTicket",
                resource_id=ticket.id,
                summary=f"Updated support ticket {ticket.ticket_number} -> {ticket.status}",
                request=self.request,
            )
