"""Consistent DRF exception handler for NEXUS APIs."""
import logging
from typing import Any

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger("nexus.api")


def _extract_message(data: Any) -> str:
    if isinstance(data, dict):
        if "detail" in data:
            return str(data["detail"])
        for value in data.values():
            if isinstance(value, list) and value:
                return str(value[0])
            if isinstance(value, str):
                return value
    if isinstance(data, list) and data:
        return str(data[0])
    return "An unexpected error occurred."


def nexus_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        code = getattr(exc, "default_code", "error")
        message = _extract_message(response.data)
        response.data = {
            "error": {
                "code": str(code),
                "message": message,
                "details": response.data,
            }
        }
        return response

    logger.exception("Unhandled API exception in %s", context.get("view"))
    return Response(
        {
            "error": {
                "code": "server_error",
                "message": "An internal server error occurred. Please try again later.",
                "details": None,
            }
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
