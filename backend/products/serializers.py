from rest_framework import serializers

from config.localization import format_inr

from .models import Product, ProductCategory


class ProductCategorySerializer(serializers.ModelSerializer):
    product_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = ProductCategory
        fields = ["id", "name", "slug", "description", "is_active", "product_count", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    price_display = serializers.SerializerMethodField()
    available_stock = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id",
            "sku",
            "name",
            "product_type",
            "description",
            "category",
            "category_name",
            "image_url",
            "unit_of_measurement",
            "selling_price_inr",
            "cost_price_inr",
            "gst_rate",
            "currency",
            "price_display",
            "gsm_weight",
            "available_stock",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "currency", "created_at", "updated_at"]

    def get_price_display(self, obj: Product) -> str:
        return format_inr(obj.selling_price_inr)

    def get_available_stock(self, obj: Product) -> int | None:
        # Populated dynamically when inventory app is installed (Stage 3).
        if hasattr(obj, "inventory_items"):
            total = sum(max(item.current_stock - item.reserved_stock, 0) for item in obj.inventory_items.all())
            return total
        return None
