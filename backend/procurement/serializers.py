from rest_framework import serializers

from config.localization import format_date_ist, format_inr
from products.models import Product
from suppliers.models import Supplier
from warehouses.models import Warehouse

from .models import PurchaseOrder, PurchaseOrderItem


class PurchaseOrderItemReadSerializer(serializers.ModelSerializer):
    product_sku = serializers.CharField(source="product.sku", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    outstanding_quantity = serializers.IntegerField(read_only=True)
    line_total_display = serializers.SerializerMethodField()

    class Meta:
        model = PurchaseOrderItem
        fields = [
            "id",
            "product",
            "product_sku",
            "product_name",
            "ordered_quantity",
            "received_quantity",
            "outstanding_quantity",
            "unit_cost_inr",
            "gst_rate",
            "tax_inr",
            "line_total_inr",
            "line_total_display",
        ]

    def get_line_total_display(self, obj) -> str:
        return format_inr(obj.line_total_inr)


class PurchaseOrderSerializer(serializers.ModelSerializer):
    supplier_name = serializers.CharField(source="supplier.name", read_only=True)
    supplier_code = serializers.CharField(source="supplier.supplier_code", read_only=True)
    warehouse_name = serializers.CharField(source="destination_warehouse.name", read_only=True)
    warehouse_code = serializers.CharField(source="destination_warehouse.code", read_only=True)
    approved_by_name = serializers.CharField(source="approved_by.full_name", read_only=True, default="")
    items = PurchaseOrderItemReadSerializer(many=True, read_only=True)
    order_date_display = serializers.SerializerMethodField()
    expected_delivery_display = serializers.SerializerMethodField()
    subtotal_display = serializers.SerializerMethodField()
    tax_display = serializers.SerializerMethodField()
    total_display = serializers.SerializerMethodField()

    class Meta:
        model = PurchaseOrder
        fields = [
            "id",
            "po_number",
            "supplier",
            "supplier_code",
            "supplier_name",
            "destination_warehouse",
            "warehouse_code",
            "warehouse_name",
            "approved_by",
            "approved_by_name",
            "order_date",
            "order_date_display",
            "expected_delivery_date",
            "expected_delivery_display",
            "status",
            "currency",
            "subtotal_inr",
            "subtotal_display",
            "tax_inr",
            "tax_display",
            "total_inr",
            "total_display",
            "notes",
            "items",
            "created_at",
            "updated_at",
        ]

    def get_order_date_display(self, obj) -> str:
        return format_date_ist(obj.order_date)

    def get_expected_delivery_display(self, obj) -> str:
        return format_date_ist(obj.expected_delivery_date)

    def get_subtotal_display(self, obj) -> str:
        return format_inr(obj.subtotal_inr)

    def get_tax_display(self, obj) -> str:
        return format_inr(obj.tax_inr)

    def get_total_display(self, obj) -> str:
        return format_inr(obj.total_inr)


class POItemWriteSerializer(serializers.Serializer):
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.all())
    ordered_quantity = serializers.IntegerField(min_value=1, max_value=1000000)
    unit_cost_inr = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)


class POCreateSerializer(serializers.Serializer):
    supplier = serializers.PrimaryKeyRelatedField(queryset=Supplier.objects.filter(is_active=True))
    destination_warehouse = serializers.PrimaryKeyRelatedField(queryset=Warehouse.objects.filter(is_active=True))
    expected_delivery_date = serializers.DateField()
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    items = POItemWriteSerializer(many=True, allow_empty=False)


class POReceiveItemSerializer(serializers.Serializer):
    item_id = serializers.UUIDField()
    received_quantity = serializers.IntegerField(min_value=1)
    rejected_quantity = serializers.IntegerField(min_value=0, default=0)


class POReceiveSerializer(serializers.Serializer):
    actual_delivery_date = serializers.DateField(required=False)
    quality_notes = serializers.CharField(required=False, allow_blank=True, default="")
    items = POReceiveItemSerializer(many=True, allow_empty=False)
