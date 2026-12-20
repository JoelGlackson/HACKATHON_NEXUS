"""ASGI config for NEXUS (supports HTTP + WebSockets via Django Channels)."""
import os

from channels.routing import ProtocolTypeRouter
from django.core.asgi import get_asgi_application

env = os.environ.get("DJANGO_ENV", "dev").lower()
default_settings = "config.settings.prod" if env == "prod" else "config.settings.dev"
os.environ.setdefault("DJANGO_SETTINGS_MODULE", default_settings)

django_asgi_app = get_asgi_application()

application = ProtocolTypeRouter(
    {
        "http": django_asgi_app,
        # WebSocket routes will be registered here in Phase 3 (shipments) & Phase 7 (notifications)
    }
)
