"""System health check endpoint reporting DB, Redis, SMTP, GPS, and Routing integration readiness."""
from urllib.parse import urlparse
import socket

from django.conf import settings
from django.db import connection
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


def _probe_redis() -> dict:
    redis_url = getattr(settings, "REDIS_URL", "")
    if not redis_url:
        return {"configured": False, "connected": False, "mode": "in_memory_fallback"}
    try:
        parsed = urlparse(redis_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 6379
        with socket.create_connection((host, port), timeout=1.5):
            return {"configured": True, "connected": True, "mode": "redis"}
    except OSError:
        return {"configured": True, "connected": False, "mode": "redis_unreachable"}


def _routing_status() -> dict:
    if getattr(settings, "MAPBOX_ACCESS_TOKEN", ""):
        return {"provider": "mapbox", "traffic_capable": True}
    if getattr(settings, "HERE_API_KEY", ""):
        return {"provider": "here", "traffic_capable": True}
    if getattr(settings, "GOOGLE_MAPS_API_KEY", ""):
        return {"provider": "google", "traffic_capable": True}
    return {"provider": "osrm_with_haversine_fallback", "traffic_capable": False}


class HealthCheckView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=["System"],
        summary="API health check with DB, Redis, SMTP, GPS, and routing readiness",
        responses={200: dict},
    )
    def get(self, request):
        db_ok = True
        db_error = None
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except Exception as exc:  # pragma: no cover
            db_ok = False
            db_error = str(exc)

        redis_info = _probe_redis()
        routing_info = _routing_status()

        payload = {
            "status": "ok" if db_ok else "degraded",
            "service": "NEXUS API",
            "version": "1.0.0",
            "timezone": settings.TIME_ZONE,
            "database": {
                "connected": db_ok,
                "engine": settings.ACTIVE_DB_LABEL,
            },
            "redis": redis_info,
            "email": {
                "mode": "smtp" if settings.EMAIL_HOST else "console_dev",
                "configured": bool(settings.EMAIL_HOST),
            },
            "gps": {
                "provider": settings.GPS_PROVIDER,
                "external_api_configured": bool(settings.LIVE_GPS_API_URL),
                "stale_threshold_minutes": settings.GPS_STALE_MINUTES,
            },
            "routing": routing_info,
        }
        if db_error:
            payload["database"]["error"] = db_error
        return Response(payload, status=status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE)
