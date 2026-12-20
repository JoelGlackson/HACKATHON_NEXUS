from django.db.models import Count
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import permissions, viewsets

from audit.models import AuditLog
from audit.services import log_audit_event
from users.constants import (
    ROLE_OPERATIONS_ADMIN,
    ROLE_PROCUREMENT_MANAGER,
    ROLE_SUPER_ADMIN,
    ROLE_WAREHOUSE_MANAGER,
)

from .models import Product, ProductCategory
from .serializers import ProductCategorySerializer, ProductSerializer

CATALOG_MANAGERS = (
    ROLE_SUPER_ADMIN,
    ROLE_OPERATIONS_ADMIN,
    ROLE_WAREHOUSE_MANAGER,
    ROLE_PROCUREMENT_MANAGER,
)


class IsCatalogManagerOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view) -> bool:
        if request.method in permissions.SAFE_METHODS:
            return bool(request.user and request.user.is_authenticated)
        return bool(request.user and request.user.is_authenticated and request.user.has_any_role(CATALOG_MANAGERS))


@extend_schema_view(
    list=extend_schema(tags=["Products"], summary="List product categories"),
    create=extend_schema(tags=["Products"], summary="Create product category"),
)
class ProductCategoryViewSet(viewsets.ModelViewSet):
    queryset = ProductCategory.objects.annotate(product_count=Count("products"))
    serializer_class = ProductCategorySerializer
    permission_classes = [IsCatalogManagerOrReadOnly]
    search_fields = ["name", "slug", "description"]
    filterset_fields = ["is_active"]
    pagination_class = None


@extend_schema_view(
    list=extend_schema(tags=["Products"], summary="List products in INR"),
    retrieve=extend_schema(tags=["Products"], summary="Retrieve product details"),
    create=extend_schema(tags=["Products"], summary="Create product"),
    partial_update=extend_schema(tags=["Products"], summary="Update product"),
)
class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [IsCatalogManagerOrReadOnly]
    search_fields = ["sku", "name", "description", "category__name"]
    filterset_fields = ["category", "is_active", "product_type"]
    ordering_fields = ["name", "selling_price_inr", "created_at", "sku"]
    ordering = ["name"]

    def get_queryset(self):
        qs = Product.objects.select_related("category")
        if hasattr(Product, "inventory_items"):
            qs = qs.prefetch_related("inventory_items")
        return qs

    def perform_create(self, serializer):
        product = serializer.save()
        log_audit_event(
            action="product.created",
            category=AuditLog.Category.INVENTORY,
            actor=self.request.user,
            resource_type="Product",
            resource_id=product.id,
            summary=f"Created product {product.sku} ({product.name})",
            metadata={"price_inr": str(product.selling_price_inr)},
            request=self.request,
        )

    def perform_update(self, serializer):
        product = serializer.save()
        log_audit_event(
            action="product.updated",
            category=AuditLog.Category.INVENTORY,
            actor=self.request.user,
            resource_type="Product",
            resource_id=product.id,
            summary=f"Updated product {product.sku}",
            metadata={"price_inr": str(product.selling_price_inr)},
            request=self.request,
        )
