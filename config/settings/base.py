"""Django settings for comment-je-vote.

Configuration is split by environment (base/dev/prod). No secrets are
hard-coded here; they come from environment variables.
"""

import os
from pathlib import Path

# config/settings/base.py -> three parents up is the project root.
# config/settings/base.py.parent = config/settings
# config/settings/base.py.parent.parent = config
# config/settings/base.py.parent.parent.parent = project root
BASE_DIR = Path(__file__).resolve().parents[2]


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


# --- Core ---------------------------------------------------------------

DEBUG = False

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Project applications
    "apps.candidates",
    "apps.periods",
    "apps.participants",
    "apps.ballots",
    "apps.counting",
    "apps.results",
    "apps.demographics",
    "apps.notifications",
    "apps.audit",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "config.middleware.SecurityHeadersMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "django.template.context_processors.i18n",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"


# --- Database -----------------------------------------------------------

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("DATABASE_NAME", "comment_je_vote"),
        "USER": env("DATABASE_USER", "comment_je_vote"),
        "PASSWORD": env("DATABASE_PASSWORD", ""),
        "HOST": env("DATABASE_HOST", "127.0.0.1"),
        "PORT": env("DATABASE_PORT", "5432"),
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# --- Auth / security -----------------------------------------------------

AUTH_PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
]

LOGIN_URL = "admin:login"
LOGIN_REDIRECT_URL = "admin:index"
LOGOUT_REDIRECT_URL = "admin:login"

# Session security. IP addresses are never used to identify participants.
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SESSION_EXPIRE_AT_BROWSER_CLOSE = False
# Inactivity expiry, per spec (recommended 30 days).
SESSION_COOKIE_AGE = 30 * 24 * 60 * 60

X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "same-origin"
SECURE_CONTENT_TYPE_NOSNIFF = True

# Admin URL prefix (used by the CSP middleware to pick a compatible policy).
ADMIN_URL_PREFIX = "/admin/"


# --- Logging -------------------------------------------------------------

# Structured, production-oriented logging. A plain-text "epoch" console
# formatter with context keeps per-request/task correlation fields visible in
# plain logs; gunicorn access/error loggers are named so operator config can
# target them. A Sentry DSN hook is attached only when the SENTRY_DSN
# environment variable is set (no hard dependency otherwise).

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "epoch": {
            "format": (
                "[%(asctime)s] %(levelname)s %(name)s "
                "%(message)s (%(funcName)s:%(lineno)d)"
            ),
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "epoch",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": env("DJANGO_LOG_LEVEL", "INFO"),
    },
    "loggers": {
        "django.request": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
        "gunicorn.access": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        "gunicorn.error": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
        "comment_je_vote": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
    },
}

# Optional error-tracking: attach a Sentry handler when configured. This runs
# at import time without hard-coding any dependency (sentry_sdk is only
# imported when a DSN is present).
if env("SENTRY_DSN"):
    try:  # pragma: no cover - exercised only in deployments with a DSN set.
        import sentry_sdk
        from sentry_sdk.integrations.django import DjangoIntegration

        sentry_sdk.init(
            dsn=env("SENTRY_DSN"),
            integrations=[DjangoIntegration()],
            environment=env("SENTRY_ENV", "production"),
            traces_sample_rate=float(env("SENTRY_TRACES_SAMPLE_RATE", "0.0")),
            send_default_pii=False,
        )
    except ImportError:  # pragma: no cover - sentry_sdk absent out of the box.
        pass

# --- i18n ----------------------------------------------------------------

# French is the default language; English is fully supported.
LANGUAGE_CODE = "fr"
LANGUAGES = [
    ("fr", "Français"),
    ("en", "English"),
]

USE_I18N = True
USE_L10N = True
TIME_ZONE = "UTC"
USE_TZ = True

LOCALE_PATHS = [BASE_DIR / "locale"]

# --- Static / media -------------------------------------------------------

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

# WhiteNoise serves compressed/immutable static files at request time even
# with the plain backend. Production opts into the manifest-and-hashed-storage
# backend (see config/settings/prod.py) so cached filenames are generated at
# collectstatic time.
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

# --- Results ----------------------------------------------------------------

# Minimum number of seconds between two on-request result recounts for the
# same voting period. Enters via ``recount_periods``; the results page uses
# it as a debounce so repeated GETs are stable instead of appending a fresh
# ``CalculationRun`` every time (the fixed Phase B1 behaviour).
RESULTS_REFRESH_SECONDS = 300

# --- Email ----------------------------------------------------------------

EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "noreply@example.invalid")

# --- Publication notifications (app: notifications) ------------------------

# Optional base64-encoded 32-byte key for AES-GCM encryption of stored
# notification emails. When unset, derive from SECRET_KEY (dev/test default).
NOTIFICATION_ENCRYPTION_KEY = env("NOTIFICATION_ENCRYPTION_KEY", "")

# Retries before a notification request is scheduled for purge, and how long
# a failed request is retained before being deleted.
NOTIFY_MAX_ATTEMPTS = 5
NOTIFY_DELETE_AFTER_DAYS = 7

# --- Abuse controls (app: ballots) -----------------------------------------

# Ballot-submission rate limit, keyed on the session participant (not IP),
# applied to POSTs on the ballot page. Format "N/period" with period in
# s/m/h/d.
BALLOT_RATELIMIT_RATE = "20/m"
