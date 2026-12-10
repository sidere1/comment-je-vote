"""Security-response headers (Phase E1)."""

import pytest

from django.urls import reverse


def _headers(response):
    return {k.lower(): v for k, v in response.items()}


@pytest.mark.django_db
def test_public_page_has_security_headers(client):
    response = client.get(reverse("periods:home"))
    h = _headers(response)
    # CSP present with a strict script-src, but inline styles allowed (charts).
    csp = h["content-security-policy"]
    assert "script-src 'self'" in csp
    assert "script-src" in csp and "unsafe-inline" not in csp.split(";")[0]
    assert "style-src 'self' 'unsafe-inline'" in csp
    assert "object-src 'none'" in csp
    assert "frame-ancestors 'none'" in csp
    # Permissions-Policy disables cost-heavy features.
    assert "camera=()" in h["permissions-policy"]
    # CORP same-origin + Django default nosniff.
    assert h["cross-origin-resource-policy"] == "same-origin"
    assert h["x-content-type-options"] == "nosniff"


@pytest.mark.django_db
def test_admin_page_gets_compatible_csp(client):
    # Admin login is unauthenticated-accessible and uses inline scripts.
    response = client.get("/admin/login/")
    h = _headers(response)
    csp = h["content-security-policy"]
    assert "script-src 'self' 'unsafe-inline'" in csp
    assert "frame-ancestors 'self'" in csp


@pytest.mark.django_db
def test_inline_style_header_still_renders_with_csp(client):
    # Ensure our policy configuration does not prohibit the public page body.
    response = client.get(reverse("periods:home"))
    assert response.status_code == 200
