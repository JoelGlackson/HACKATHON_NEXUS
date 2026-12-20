from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CustomerProfileViewSet, SupportTicketViewSet

router = DefaultRouter()
router.register("customers", CustomerProfileViewSet, basename="customer")
router.register("support-tickets", SupportTicketViewSet, basename="support-ticket")

urlpatterns = [
    path("", include(router.urls)),
]
