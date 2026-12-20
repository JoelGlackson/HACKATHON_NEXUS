from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import PermissionViewSet, PlatformSummaryView, RoleViewSet, UserViewSet

router = DefaultRouter()
router.register("users", UserViewSet, basename="user")
router.register("roles", RoleViewSet, basename="role")
router.register("permissions", PermissionViewSet, basename="permission")

urlpatterns = [
    path("platform/summary/", PlatformSummaryView.as_view(), name="platform-summary"),
    path("", include(router.urls)),
]
