from rest_framework import serializers

from config.localization import format_datetime_ist, format_inr
from products.models import Product
from warehouses.models import Warehouse

from .models import Inventory, InventoryTransaction


class InventorySerializer(serializers.ModelSerializer):
    product_sku = serializers.CharField(source="product.sku", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    unit_of_measurement = serializers.CharField(source="product.unit_of_measurement", read_only=True)
    warehouse_code = serializers.CharField(source="warehouse.code", read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    warehouse_city = serializers.CharField(source="warehouse.city", read_only=True)
    available_stock = serializers.IntegerField(read_only=True)
    stock_status = serializers.CharField(read_only=True)
    stock_value_inr = serializers.SerializerMethodField()
    stock_value_display = serializers.SerializerMethodField()

    class Meta:
        model = Inventory
        fields = [
            "id",
            "product",
            "product_sku",
            "product_name",
            "unit_of_measurement",
            "warehouse",
            "warehouse_code",
            "warehouse_name",
            "warehouse_city",
            "current_stock",
            "reserved_stock",
            "available_stock",
            "minimum_stock",
            "maximum_stock",
            "reorder_level",
            "stock_status",
            "stock_value_inr",
            "stock_value_display",
            "updated_at",
        ]

    def get_stock_value_inr(self, obj: Inventory) -> str:
        val = obj.current_stock * obj.product.cost_price_inr
        return f"{val:.2f}"

    def get_stock_value_display(self, obj: Inventory) -> str:
        return format_inr(obj.current_stock * obj.product.cost_price_inr)


class InventoryTransactionSerializer(serializers.ModelSerializer):
    product_sku = serializers.CharField(source="product.sku", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    warehouse_code = serializers.CharField(source="warehouse.code", read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    performed_by_name = serializers.CharField(source="performed_by.full_name", read_only=True, default="System")
    timestamp_display = serializers.SerializerMethodField()

    class Meta:
        model = InventoryTransaction
        fields = [
            "id",
            "product",
            "product_sku",
            "product_name",
            "warehouse",
            "warehouse_code",
            "warehouse_name",
            "transaction_type",
            "quantity",
            "previous_stock",
            "updated_stock",
            "reference_number",
            "related_order_id",
            "related_po_id",
            "reason",
            "performed_by",
            "performed_by_name",
            "created_at",
            "timestamp_display",
        ]

    def get_timestamp_display(self, obj) -> str:
        return format_datetime_ist(obj.created_at)


class StockMovementSerializer(serializers.Serializer):
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.filter(product_type="raw_material"))
    warehouse = serializers.PrimaryKeyRelatedField(queryset=Warehouse.objects.all())
    quantity = serializers.IntegerField(min_value=1, max_value=1000000)
    reference_number = serializers.CharField(required=False, allow_blank=True, default="")
    reason = serializers.CharField(required=False, allow_blank=True, default="")
    is_damaged = serializers.BooleanField(required=False, default=False)


class StockTransferSerializer(serializers.Serializer):
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.filter(product_type="raw_material"))
    from_warehouse = serializers.PrimaryKeyRelatedField(queryset=Warehouse.objects.all())
    to_warehouse = serializers.PrimaryKeyRelatedField(queryset=Warehouse.objects.all())
    quantity = serializers.IntegerField(min_value=1, max_value=1000000)
    reason = serializers.CharField(required=False, allow_blank=True, default="")


class StockAdjustmentSerializer(serializers.Serializer):
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.filter(product_type="raw_material"))
    warehouse = serializers.PrimaryKeyRelatedField(queryset=Warehouse.objects.all())
    new_stock = serializers.IntegerField(min_value=0, max_value=10000000)
    reason = serializers.CharField(required=False, allow_blank=True, default="")
