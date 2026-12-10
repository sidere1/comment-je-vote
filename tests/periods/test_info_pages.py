"""Tests for method-explanation pages (A3) and informational pages (A4)."""

import pytest

from apps.periods.methods_content import METHODS, PARTIAL_COMPLETION_ALLOWED


def _body(response):
    return response.content.decode()


@pytest.mark.django_db
def test_method_detail_page_renders_all_sections(client):
    response = client.get("/fr/methodes/irv/")
    assert response.status_code == 200
    body = _body(response)
    for title in ("Principe", "Fonctionnement du vote", "Règle de dépouillement",
                  "Principaux avantages", "Principales limites"):
        assert title in body
    # IRV is one of the methods where partial completion is allowed.
    assert "pas nécessaire de renseigner tous les candidats" in body


@pytest.mark.django_db
def test_every_method_has_explanation_page(client):
    for code in METHODS:
        response = client.get(f"/fr/methodes/{code}/")
        assert response.status_code == 200, code
        body = _body(response)
        assert "Règle de dépouillement" in body
        assert "Principales limites" in body


@pytest.mark.django_db
def test_plurality_explanation_mentions_no_blank_and_no_majority(client):
    """Plurality text matches content.md §4.1: no 50% requirement, blank available."""
    response = client.get("/fr/methodes/plurality/")
    body = _body(response)
    assert "vote blanc" in body
    assert "50" in body


@pytest.mark.django_db
def test_method_detail_nav_lists_other_methods(client):
    response = client.get("/fr/methodes/approval/")
    body = _body(response)
    assert "method_detail" in body or "methodes/" in body


def test_partial_completion_flag():
    # Per content.md §6, approval/score/mj/irv allow partial completion.
    assert PARTIAL_COMPLETION_ALLOWED == {"approval", "score", "majority_judgment", "irv"}
    assert "plurality" not in PARTIAL_COMPLETION_ALLOWED
    assert "two_round" not in PARTIAL_COMPLETION_ALLOWED


@pytest.mark.django_db
def test_about_page(client):
    response = client.get("/fr/a-propos/")
    assert response.status_code == 200
    assert "À propos" in _body(response)


@pytest.mark.django_db
def test_methodology_page(client):
    response = client.get("/fr/methodologie/")
    assert response.status_code == 200
    body = _body(response)
    assert "randomisé" in body or "randomis" in body


@pytest.mark.django_db
def test_limitations_page(client):
    response = client.get("/fr/limites/")
    assert response.status_code == 200
    assert "échantillon" in _body(response)


@pytest.mark.django_db
def test_privacy_page_is_separate(client):
    response = client.get("/fr/confidentialite/")
    assert response.status_code == 200
    body = _body(response)
    assert "Confidentialité" in body
    assert "bulletin" in body or "bulletins" in body


@pytest.mark.django_db
def test_home_renders_rich_intro(client):
    response = client.get("/fr/")
    assert response.status_code == 200
    body = _body(response)
    assert "Et si le mode de scrutin changeait le résultat" in body
    assert "Il existe d'autres manières d'exprimer ses préférences" in body


@pytest.mark.django_db
def test_language_switcher_present(client):
    response = client.get("/fr/")
    body = _body(response)
    assert "translate_url" in body or 'hreflang="en"' in body
