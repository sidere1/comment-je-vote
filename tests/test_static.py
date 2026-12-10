"""Static pipeline (Phase E3)."""

import pytest

from django.conf import settings
from django.contrib.staticfiles import finders


def test_findstatic_finds_css_base():
    """finders must resolve our base stylesheet across every settings env."""
    path = finders.find("css/base.css")
    assert path is not None
    assert path.endswith("base.css")


@pytest.mark.django_db
def test_home_page_serves_css_via_static_tag(client):
    """The home template renders a link using the static pipeline."""
    from django.urls import reverse

    response = client.get(reverse("periods:home"))
    assert response.status_code == 200
    assert b"css/base.css" in response.content


def test_prod_static_storage_uses_whitenoise_manifest():
    """Production opts into the hashed/compressed WhiteNoise storage."""
    import config.settings.prod as prod
    assert prod.STORAGES["staticfiles"]["BACKEND"] == "whitenoise.storage.CompressedManifestStaticFilesStorage"


def test_whitenoise_middleware_installed_before_session():
    """WhiteNoise must sit early in the middleware stack (before session)."""
    names = [m for m in settings.MIDDLEWARE if "WhiteNoise" in m]
    assert names, "WhiteNoiseMiddleware is not installed"
    # It must precede the session middleware so static is served first.
    wi = settings.MIDDLEWARE.index(names[0])
    si = settings.MIDDLEWARE.index("django.contrib.sessions.middleware.SessionMiddleware")
    assert wi < si


def test_static_url_resolves_relative():
    """STATIC_URL is a relative URL the browser resolves against the host."""
    assert settings.STATIC_URL.endswith("static/")
