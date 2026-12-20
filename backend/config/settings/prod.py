"""Production settings for NEXUS — strictly enforces PostgreSQL, strong secret key, and HTTPS security."""
import os
from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F401,F403

DEBUG = False
EXPOSE_DEV_AUTH_TOKENS = False

if (
    not os.environ.get("DJANGO_SECRET_KEY")
    or SECRET_KEY.startswith("dev-only-")  # noqa: F405
    or len(SECRET_KEY) < 32  # noqa: F405
):
    raise ImproperlyConfigured("DJANGO_SECRET_KEY must be set to a strong random value (32+ chars) in production.")

if DB_ENGINE != "postgresql":  # noqa: F405
    raise ImproperlyConfigured("PostgreSQL (DB_ENGINE=postgresql) is required in production.")

if not ALLOWED_HOSTS or ALLOWED_HOSTS == ["*"]:  # noqa: F405
    raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS must list explicit production hostnames.")

# Trust HTTPS termination header from Nginx / reverse proxy
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"
SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)  # noqa: F405
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = "Lax"
SECURE_HSTS_SECONDS = int(os.environ.get("SECURE_HSTS_SECONDS", "31536000"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Prevent accidental open dev CORS origins in production
CORS_ALLOW_ALL_ORIGINS = False

# Disable browsable DRF renderer in production
REST_FRAMEWORK = {
    **REST_FRAMEWORK,  # noqa: F405
    "DEFAULT_RENDERER_CLASSES": ("rest_framework.renderers.JSONRenderer",),
}
