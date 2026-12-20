from django.urls import path

from .consumers import ShipmentTrackingConsumer

websocket_urlpatterns = [
    path("ws/shipments/<str:tracking_id>/", ShipmentTrackingConsumer.as_asgi()),
]
