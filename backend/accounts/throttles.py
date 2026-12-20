"""Custom rate throttle scope for sensitive authentication endpoints."""
from rest_framework.throttling import AnonRateThrottle


class AuthRateThrottle(AnonRateThrottle):
    scope = "auth"
