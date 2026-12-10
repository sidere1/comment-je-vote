"""Development settings.

These are never used in production. Debug is on; SQLite may be used as a
convenient local fallback when PostgreSQL is not available, but the
reference database is PostgreSQL.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load the project-root .env file (if present) before any setting reads the
# environment, so DATABASE_*/DJANGO_* values from .env apply to runserver
# and other dev commands. The file is gitignored; commit .env.example.
_BASE_DIR_FOR_ENV = Path(__file__).resolve().parents[2]
load_dotenv(_BASE_DIR_FOR_ENV / ".env")

from .base import *  # noqa: F401,F403
from .base import DATABASES, INSTALLED_APPS, MIDDLEWARE

DEBUG = True

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-insecure-secret-key")

ALLOWED_HOSTS = ["*"]

# Relax session cookie security for local HTTP development.
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

DATABASES["default"] = {
    "ENGINE": "django.db.backends.postgresql",
    "NAME": os.environ.get("DATABASE_NAME", "comment_je_vote"),
    "USER": os.environ.get("DATABASE_USER", "comment_je_vote"),
    "PASSWORD": os.environ.get("DATABASE_PASSWORD", ""),
    "HOST": os.environ.get("DATABASE_HOST", "127.0.0.1"),
    "PORT": os.environ.get("DATABASE_PORT", "5432"),
}

# Locale middleware present for i18n in dev too.
if "django.middleware.locale.LocaleMiddleware" not in MIDDLEWARE:
    MIDDLEWARE.insert(1, "django.middleware.locale.LocaleMiddleware")
if "debug_toolbar" in INSTALLED_APPS:
    del INSTALLED_APPS[INSTALLED_APPS.index("debug_toolbar")]

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
