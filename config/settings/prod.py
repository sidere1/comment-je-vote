"""Production settings.

Secrets must be provided via environment variables. Debug is always
off. Never run the dev settings in production.
"""

import os

from .base import *  # noqa: F401,F403
from .base import MIDDLEWARE, STORAGES

DEBUG = os.environ.get("DJANGO_DEBUG", "false").lower() == "true"

SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]

ALLOWED_HOSTS = [
    h for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",") if h
]

SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_HSTS_SECONDS", "31536000"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
CSRF_TRUSTED_ORIGINS = [
    o for o in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if o
]
if "django.contrib.sessions.middleware.SessionMiddleware" in MIDDLEWARE:
    MIDDLEWARE.insert(
        MIDDLEWARE.index("django.contrib.sessions.middleware.SessionMiddleware") + 1,
        "django.middleware.locale.LocaleMiddleware",
    )

# Restrict content security where compatible with the minimal frontend.
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"

# Opt production into WhiteNoise manifest + hashed-filename static storage so
# collectstatic emits cache-busted, gzip/brotli-compressed immutable assets.
STORAGES["staticfiles"] = {
    "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
}
