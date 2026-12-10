"""End-to-end tests for the two-round public ballot flow (A1).

Covers: round-1 ballot with no blank option, second-round gating on the
first-round threshold, top-two qualifiers, elected-in-first-round, and
stage isolation on the page.
"""

import pytest

from apps.ballots.models import Ballot, StageCode
from apps.ballots.services import submit_ballot
from tests.ballots.conftest import make_participant
from tests.periods.conftest import make_candidate, make_period_open


def _url(period, lang="fr"):
    return f"/{lang}/{period.slug}/"


def _body(response):
    return response.content.decode()


@pytest.mark.django_db
def test_round1_form_has_no_blank_option(client):
    period = make_period_open()
    make_candidate(period, "Alpha")
    body = _body(client.get(_url(period)))
    assert 'name="stage" value="round_1"' in body
    # Two-round has no blank option: within the two-round block there is no
    # vote-blanc choice (the plurality block on the same page does offer one).
    two_round_block = body.split('id="two-round-title"', 1)[1]
    two_round_block = two_round_block.split("Modes de scrutin alternatifs", 1)[0]
    assert "Vote blanc" not in two_round_block


@pytest.mark.django_db
def test_round1_vote_persists_with_stage(client):
    period = make_period_open()
    c = make_candidate(period, "Alpha")
    response = client.post(
        _url(period),
        {
            "method": "two_round",
            "stage": "round_1",
            "choices": str(c.id),
            "idempotency_key": "tr-r1",
        },
    )
    assert response.status_code == 302
    ballot = Ballot.objects.get(period=period, method_code="two_round")
    assert ballot.stage_code == StageCode.ROUND_1
    assert ballot.is_blank is False
    entry = ballot.entries.get()
    assert str(entry.period_candidate_id) == str(c.id)
    assert entry.selected is True


@pytest.mark.django_db
def test_round2_not_open_below_threshold(client):
    period = make_period_open()
    period.first_round_threshold = 2
    period.save()
    make_candidate(period, "Alpha")
    body = _body(client.get(_url(period)))
    # Round-1 form present; second round not yet open.
    assert 'name="stage" value="round_1"' in body
    assert 'name="stage" value="round_2"' not in body
    assert "pas encore ouvert" in body


@pytest.mark.django_db
def test_round2_opens_with_qualifiers_at_threshold(client):
    period = make_period_open()
    period.first_round_threshold = 2
    period.save()
    alpha = make_candidate(period, "Alpha")
    bravo = make_candidate(period, "Bravo")
    make_candidate(period, "Charlie")
    submit_ballot(period, make_participant(period), "two_round", "round_1", {"selected": str(alpha.id)})
    submit_ballot(period, make_participant(period), "two_round", "round_1", {"selected": str(bravo.id)})

    body = _body(client.get(_url(period)))
    assert 'name="stage" value="round_2"' in body
    # Round-2 form lists the two qualifiers (Alpha and Bravo).
    assert alpha.display_name in body
    assert bravo.display_name in body


@pytest.mark.django_db
def test_round2_vote_persists_with_stage(client):
    period = make_period_open()
    period.first_round_threshold = 2
    period.save()
    alpha = make_candidate(period, "Alpha")
    bravo = make_candidate(period, "Bravo")
    submit_ballot(period, make_participant(period), "two_round", "round_1", {"selected": str(alpha.id)})
    submit_ballot(period, make_participant(period), "two_round", "round_1", {"selected": str(bravo.id)})

    response = client.post(
        _url(period),
        {
            "method": "two_round",
            "stage": "round_2",
            "choices": str(alpha.id),
            "idempotency_key": "tr-r2",
        },
    )
    assert response.status_code == 302
    round2 = Ballot.objects.get(
        period=period, method_code="two_round", stage_code=StageCode.ROUND_2
    )
    entry = round2.entries.get()
    assert str(entry.period_candidate_id) == str(alpha.id)


@pytest.mark.django_db
def test_elected_round1_absolute_majority_no_round2(client):
    period = make_period_open()
    period.first_round_threshold = 2
    period.save()
    alpha = make_candidate(period, "Alpha")
    make_candidate(period, "Bravo")
    submit_ballot(period, make_participant(period), "two_round", "round_1", {"selected": str(alpha.id)})
    submit_ballot(period, make_participant(period), "two_round", "round_1", {"selected": str(alpha.id)})

    body = _body(client.get(_url(period)))
    # Alpha holds an absolute majority -> no second round.
    assert 'name="stage" value="round_2"' not in body
    assert "majorit" in body


@pytest.mark.django_db
def test_round2_vote_rejected_when_not_open(client):
    period = make_period_open()
    period.first_round_threshold = 5
    period.save()
    alpha = make_candidate(period, "Alpha")
    make_candidate(period, "Ac")
    # One ballot only -> round 2 not open; direct round_2 submission rejected.
    submit_ballot(period, make_participant(period), "two_round", "round_1", {"selected": str(alpha.id)})
    response = client.post(
        _url(period),
        {
            "method": "two_round",
            "stage": "round_2",
            "choices": str(alpha.id),
            "idempotency_key": "tr-r2-bad",
        },
    )
    assert response.status_code == 302
    assert not Ballot.objects.filter(
        period=period, method_code="two_round", stage_code=StageCode.ROUND_2
    ).exists()


@pytest.mark.django_db
def test_two_round_results_page_shows_first_and_second_round(client):
    period = make_period_open()
    period.first_round_threshold = 2
    period.save()
    alpha = make_candidate(period, "Alpha")
    bravo = make_candidate(period, "Bravo")
    make_candidate(period, "Charlie")
    submit_ballot(period, make_participant(period), "two_round", "round_1", {"selected": str(alpha.id)})
    submit_ballot(period, make_participant(period), "two_round", "round_1", {"selected": str(bravo.id)})
    submit_ballot(period, make_participant(period), "two_round", "round_2", {"selected": str(alpha.id)})
    submit_ballot(period, make_participant(period), "two_round", "round_2", {"selected": str(bravo.id)})

    response = client.get(_url(period) + "results/")
    assert response.status_code == 200
    body = _body(response)
    assert "Premier tour" in body
    assert "Second tour" in body
    assert "Participation" in body
    assert alpha.display_name in body
    assert bravo.display_name in body
