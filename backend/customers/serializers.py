from rest_framework import serializers

from config.localization import format_indian_phone, normalize_indian_phone

from .models import CustomerProfile, SupportTicket


class CustomerProfileSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)
    user_name = serializers.CharField(source="user.full_name", read_only=True)
    phone_display = serializers.SerializerMethodField()
    formatted_address = serializers.CharField(read_only=True)

    class Meta:
        model = CustomerProfile
        fields = [
            "id",
            "user",
            "user_email",
            "user_name",
            "customer_code",
            "phone",
            "phone_display",
            "company_name",
            "gst_number",
            "billing_address",
            "billing_pin_code",
            "address_line1",
            "address_line2",
            "locality",
            "city",
            "district",
            "state",
            "pin_code",
            "country",
            "formatted_address",
            "is_active",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "customer_code", "created_at", "updated_at", "user_email", "user_name"]

    def get_phone_display(self, obj: CustomerProfile) -> str:
        return format_indian_phone(obj.phone)

    def validate_phone(self, value: str) -> str:
        return normalize_indian_phone(value)


class SupportTicketSerializer(serializers.ModelSerializer):
    customer_code = serializers.CharField(source="customer.customer_code", read_only=True)
    customer_name = serializers.CharField(source="customer.user.full_name", read_only=True)
    assigned_to_name = serializers.CharField(source="assigned_to.full_name", read_only=True, default="")

    class Meta:
        model = SupportTicket
        fields = [
            "id",
            "ticket_number",
            "customer",
            "customer_code",
            "customer_name",
            "subject",
            "description",
            "priority",
            "status",
            "assigned_to",
            "assigned_to_name",
            "resolution_notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "ticket_number", "created_at", "updated_at", "customer"]
