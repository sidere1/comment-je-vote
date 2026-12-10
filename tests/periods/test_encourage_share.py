"""Tests for the 'encourage someone else' post-vote action."""

import pytest

from tests.periods.conftest import make_candidate, make_period_open


def _url(period, lang="fr"):
    return f"/{lang}/{period.slug}/"


def _body(response):
    return response.content.decode()


@pytest.mark.django_db
def test_encourage_panel_absent_when_no_vote(client):
    period = make_period_open()
    make_candidate(period, "Alpha")
    body = _body(client.get(_url(period)))
    assert "Merci pour votre vote" not in body


@pytest.mark.django_db
def test_encourage_panel_shown_after_vote_redirect(client):
    period = make_period_open()
    c = make_candidate(period, "Alpha")
    client.post(
        _url(period),
        {"method": "plurality", "choices": str(c.id), "idempotency_key": "share-key"},
    )
    # Follow the 302 redirect (?voted=1) and confirm the panel is visible.
    response = client.get(_url(period), {"voted": "1"})
    body = _body(response)
    assert "Merci pour votre vote" in body
    assert "Encouragez une autre personne" in body
