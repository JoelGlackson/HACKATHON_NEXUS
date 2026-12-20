from decimal import Decimal
from rest_framework import serializers

from config.localization import (
    format_date_ist,
    format_datetime_ist,
    format_indian_phone,
    format_inr,
    normalize_indian_phone,
)
from customers.models import CustomerProfile
from products.models import Product

from .models import Order, OrderItem, OrderStatusEvent


class OrderItemReadSerializer(serializers.ModelSerializer):
    product_sku = serializers.CharField(source="product.sku", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    unit_of_measurement = serializers.CharField(source="product.unit_of_measurement", read_only=True)
    unit_price_display = serializers.SerializerMethodField()
    line_total_display = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = [
            "id",
            "product",
            "product_sku",
            "product_name",
            "unit_of_measurement",
            "quantity",
            "unit_price_inr",
            "unit_price_display",
            "gst_rate",
            "tax_inr",
            "line_total_inr",
            "line_total_display",
        ]

    def get_unit_price_display(self, obj) -> str:
        return format_inr(obj.unit_price_inr)

    def get_line_total_display(self, obj) -> str:
        return format_inr(obj.line_total_inr)


class OrderItemWriteSerializer(serializers.Serializer):
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.filter(is_active=True))
    quantity = serializers.IntegerField(min_value=1, max_value=100000)


class OrderStatusEventSerializer(serializers.ModelSerializer):
    changed_by_name = serializers.CharField(source="changed_by.full_name", read_only=True, default="System")
    timestamp_display = serializers.SerializerMethodField()

    class Meta:
        model = OrderStatusEvent
        fields = [
            "id",
            "previous_status",
            "new_status",
            "note",
            "changed_by",
            "changed_by_name",
            "created_at",
            "timestamp_display",
        ]

    def get_timestamp_display(self, obj) -> str:
        return format_datetime_ist(obj.created_at)


class OrderSerializer(serializers.ModelSerializer):
    customer_code = serializers.CharField(source="customer.customer_code", read_only=True)
    customer_name = serializers.CharField(source="customer.user.full_name", read_only=True)
    customer_company = serializers.CharField(source="customer.company_name", read_only=True)
    items = OrderItemReadSerializer(many=True, read_only=True)
    timeline = OrderStatusEventSerializer(many=True, read_only=True)
    formatted_address = serializers.CharField(read_only=True)
    contact_phone_display = serializers.SerializerMethodField()
    subtotal_display = serializers.SerializerMethodField()
    tax_display = serializers.SerializerMethodField()
    total_display = serializers.SerializerMethodField()
    order_date_display = serializers.SerializerMethodField()
    expected_delivery_display = serializers.SerializerMethodField()
    allowed_next_statuses = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            "id",
            "order_number",
            "customer",
            "customer_code",
            "customer_name",
            "customer_company",
            "contact_phone",
            "contact_phone_display",
            "address_line1",
            "address_line2",
            "locality",
            "city",
            "district",
            "state",
            "pin_code",
            "country",
            "formatted_address",
            "status",
            "allowed_next_statuses",
            "currency",
            "subtotal_inr",
            "subtotal_display",
            "tax_inr",
            "tax_display",
            "total_inr",
            "total_display",
            "expected_delivery_date",
            "expected_delivery_display",
            "order_date",
            "order_date_display",
            "notes",
            "cancellation_reason",
            "inventory_reserved",
            "items",
            "timeline",
            "created_at",
            "updated_at",
        ]

    def get_contact_phone_display(self, obj) -> str:
        return format_indian_phone(obj.contact_phone)

    def get_subtotal_display(self, obj) -> str:
        return format_inr(obj.subtotal_inr)

    def get_tax_display(self, obj) -> str:
        return format_inr(obj.tax_inr)

    def get_total_display(self, obj) -> str:
        return format_inr(obj.total_inr)

    def get_order_date_display(self, obj) -> str:
        return format_datetime_ist(obj.order_date)

    def get_expected_delivery_display(self, obj) -> str:
        return format_date_ist(obj.expected_delivery_date)

    def get_allowed_next_statuses(self, obj) -> list[str]:
        return sorted(Order.VALID_TRANSITIONS.get(obj.status, set()))


class OrderCreateSerializer(serializers.Serializer):
    """Server calculates all INR prices, GST tax, and totals strictly from Product records."""

    customer = serializers.PrimaryKeyRelatedField(
        queryset=CustomerProfile.objects.all(),
        required=False,
    )
    items = OrderItemWriteSerializer(many=True, allow_empty=False)
    contact_phone = serializers.CharField(required=False, allow_blank=True, default="")
    address_line1 = serializers.CharField(required=False, allow_blank=True, default="")
    address_line2 = serializers.CharField(required=False, allow_blank=True, default="")
    locality = serializers.CharField(required=False, allow_blank=True, default="")
    city = serializers.CharField(required=False, default="Bengaluru")
    district = serializers.CharField(required=False, allow_blank=True, default="")
    state = serializers.CharField(required=False, default="Karnataka")
    pin_code = serializers.CharField(required=False, allow_blank=True, default="")
    country = serializers.CharField(required=False, default="India")
    expected_delivery_date = serializers.DateField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True, default="")

    def validate_contact_phone(self, value: str) -> str:
        return normalize_indian_phone(value)

    def validate_pin_code(self, value: str) -> str:
        from config.localization import validate_indian_pin_code

        validate_indian_pin_code(value)
        return value.strip()

    def validate_items(self, items):
        seen = set()
        for item in items:
            pid = item["product"].id
            if pid in seen:
                raise serializers.ValidationError("Duplicate products are not allowed in a single order.")
            seen.add(pid)
        return items


class OrderStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Order.Status.choices)
    note = serializers.CharField(required=False, allow_blank=True, default="")


class OrderCancelSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True, default="Cancelled by user.")


def calculate_item_amounts(product: Product, quantity: int) -> tuple[Decimal, Decimal, Decimal]:
    unit_price = product.selling_price_inr.quantize(Decimal("0.01"))
    line_sub = (unit_price * quantity).quantize(Decimal("0.01"))
    tax = (line_sub * product.gst_rate / Decimal("100")).quantize(Decimal("0.01"))
    return unit_price, tax, (line_sub + tax).quantize(Decimal("0.01"))
