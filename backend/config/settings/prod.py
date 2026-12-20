"""Production settings for NEXUS."""
import os
from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F401,F403

DEBUG = False
EXPOSE_DEV_AUTH_TOKENS = False

if (
    not os.environ.get("DJANGO_SECRET_KEY")
    or SECRET_KEY.startswith("dev-only-")  # noqa: F405
):
    raise ImproperlyConfigured("DJANGO_SECRET_KEY must be set to a strong value in production.")

if DB_ENGINE != "postgresql":  # noqa: F405
    raise ImproperlyConfigured("PostgreSQL (DB_ENGINE=postgresql) is required in production.")

SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)  # noqa: F405
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = int(os.environ.get("SECURE_HSTS_SECONDS", "31536000"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
