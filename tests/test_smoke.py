"""Basic smoke tests to validate the project wiring (server, migrations, URLs)."""

import pytest

pytestmark = pytest.mark.django_db


def test_homepage_french(client):
    response = client.get("/fr/")
    assert response.status_code == 200
    assert response.context["LANGUAGE_CODE"] == "fr"


def test_homepage_english(client):
    response = client.get("/en/")
    assert response.status_code == 200
    assert response.context["LANGUAGE_CODE"] == "en"


def test_admin_login_renders(client):
    response = client.get("/admin/login/")
    assert response.status_code == 200
