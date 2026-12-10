"""End-to-end tests for the plurality voting page."""

import pytest

from apps.ballots.models import Ballot
from tests.periods.conftest import make_candidate, make_period_open


def _detail_url(period, lang="fr"):
    return f"/{lang}/{period.slug}/"


def _text(response):
    return response.content.decode()


@pytest.mark.django_db
def test_period_page_renders_plurality_form(client):
    period = make_period_open()
    c = make_candidate(period, "Alpha")
    response = client.get(_detail_url(period))
    assert response.status_code == 200
    assert "plurality" in _text(response) or " uninominal" in _text(response)
    assert c.display_name in _text(response)
    # The blank option must be present.
    assert "Vote blanc" in _text(response)


@pytest.mark.django_db
def test_plurality_vote_persists_and_redirects(client):
    period = make_period_open()
    c = make_candidate(period, "Alpha")
    response = client.post(
        _detail_url(period),
        {"method": "plurality", "choices": str(c.id), "idempotency_key": "key-1"},
    )
    assert response.status_code == 302
    assert Ballot.objects.filter(period=period, method_code="plurality").count() == 1
    ballot = Ballot.objects.get(period=period, method_code="plurality")
    assert ballot.is_blank is False
    entry = ballot.entries.get()
    assert str(entry.period_candidate_id) == str(c.id)
    assert entry.selected is True


@pytest.mark.django_db
def test_plurality_blank_vote(client):
    period = make_period_open()
    make_candidate(period, "Alpha")
    response = client.post(
        _detail_url(period),
        {"method": "plurality", "choices": "__blank__", "idempotency_key": "key-blank"},
    )
    assert response.status_code == 302
    ballot = Ballot.objects.get(period=period, method_code="plurality")
    assert ballot.is_blank is True


@pytest.mark.django_db
def test_approval_vote_persists(client):
    period = make_period_open()
    alpha = make_candidate(period, "Alpha")
    bravo = make_candidate(period, "Bravo")
    response = client.post(
        _detail_url(period),
        {
            "method": "approval",
            "approved": [str(alpha.id), str(bravo.id)],
            "idempotency_key": "key-approval",
        },
    )
    assert response.status_code == 302
    ballot = Ballot.objects.get(period=period, method_code="approval")
    assert ballot.is_blank is False
    approved = {str(e.period_candidate_id) for e in ballot.entries.all()}
    assert approved == {str(alpha.id), str(bravo.id)}


@pytest.mark.django_db
def test_period_page_renders_each_method_block(client):
    period = make_period_open()
    make_candidate(period, "Alpha")
    body = _text(client.get(_detail_url(period)))
    assert "Vote par approbation" in body
    assert "Jugement majoritaire" in body
    # Each block carries its method in a hidden field.
    assert 'name="method" value="plurality"' in body
    assert 'name="method" value="majority_judgment"' in body


@pytest.mark.django_db
def test_second_vote_shows_messages_without_duplicate(client):
    period = make_period_open()
    c = make_candidate(period, "Alpha")
    first = client.post(
        _detail_url(period),
        {"method": "plurality", "choices": str(c.id), "idempotency_key": "key-1"},
    )
    assert first.status_code == 302
    # A retry with the same idempotency key is idempotent.
    retry = client.post(
        _detail_url(period),
        {"method": "plurality", "choices": str(c.id), "idempotency_key": "key-1"},
    )
    assert retry.status_code == 302
    assert Ballot.objects.filter(period=period, method_code="plurality").count() == 1


@pytest.mark.django_db
def test_closed_period_does_not_show_form(client):
    import uuid

    from apps.periods.models import VotingPeriod

    period = VotingPeriod.objects.create(
        slug=f"closed-{uuid.uuid4().hex[:8]}",
        title="Closed",
        status=VotingPeriod.Status.CLOSED,
    )
    make_candidate(period, "Alpha")
    response = client.get(_detail_url(period))
    assert response.status_code == 200
    assert "Votes fermés" in _text(response)


@pytest.mark.django_db
def test_home_lists_open_periods(client):
    open_period = make_period_open("open-home-a")
    response = client.get("/fr/")
    assert response.status_code == 200
    assert open_period.title in _text(response)


@pytest.mark.django_db
def test_results_page_links_from_period(client):
    period = make_period_open()
    make_candidate(period, "Alpha")
    response = client.get(_detail_url(period))
    assert response.status_code == 200
    assert period.slug + "/results/" in _text(response)


@pytest.mark.django_db
def test_results_page_shows_plurality_winner(client):
    from tests.ballots.conftest import make_participant
    from apps.ballots.services import submit_ballot

    period = make_period_open()
    alpha = make_candidate(period, "Alpha")
    participant = make_participant(period)
    submit_ballot(period, participant, "plurality", "single", {"selected": str(alpha.id)})

    response = client.get(_detail_url(period) + "results/")
    assert response.status_code == 200
    body = _text(response)
    assert "Résultats" in body
    # The winner (Alpha) is surfaced both as winner and in the ranking.
    assert "Vainqueur" in body
    assert alpha.display_name in body


@pytest.mark.django_db
def test_results_route_resolves():
    from django.urls import reverse

    url = reverse("periods:period_results", kwargs={"slug": "demo"})
    assert url.endswith("/demo/results/")
