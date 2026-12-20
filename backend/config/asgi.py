"""ASGI config for NEXUS (supports HTTP + WebSockets via Django Channels)."""
import os

from channels.routing import ProtocolTypeRouter, URLRouter
from django.core.asgi import get_asgi_application

env = os.environ.get("DJANGO_ENV", "dev").lower()
default_settings = "config.settings.prod" if env == "prod" else "config.settings.dev"
os.environ.setdefault("DJANGO_SETTINGS_MODULE", default_settings)

django_asgi_app = get_asgi_application()

from shipments.routing import websocket_urlpatterns as shipment_ws  # noqa: E402

application = ProtocolTypeRouter(
    {
        "http": django_asgi_app,
        "websocket": URLRouter(shipment_ws),
    }
)
