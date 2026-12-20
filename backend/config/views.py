"""System health check endpoint."""
from django.conf import settings
from django.db import connection
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthCheckView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=["System"],
        summary="API health check",
        responses={200: dict},
    )
    def get(self, request):
        db_ok = True
        db_error = None
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except Exception as exc:  # pragma: no cover - defensive health check
            db_ok = False
            db_error = str(exc)

        payload = {
            "status": "ok" if db_ok else "degraded",
            "service": "NEXUS API",
            "version": "1.0.0",
            "phase": "Phase 1 — Foundation, Auth, RBAC & Audit",
            "database": {
                "connected": db_ok,
                "engine": settings.ACTIVE_DB_LABEL,
            },
            "realtime": {
                "channel_layer": "redis" if settings.REDIS_URL else "in_memory_fallback",
            },
            "email_mode": "smtp" if settings.EMAIL_HOST else "console_dev",
        }
        if db_error:
            payload["database"]["error"] = db_error
        return Response(payload, status=status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE)
