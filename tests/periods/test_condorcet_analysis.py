"""Tests for the Condorcet analysis derived from IRV rank ballots (A2)."""

import pytest

from apps.ballots.services import submit_ballot
from apps.periods.models import VotingPeriod
from tests.ballots.conftest import make_participant
from tests.periods.conftest import make_candidate, make_period_open


def _url(period):
    return f"/fr/{period.slug}/results/"


def _body(response):
    return response.content.decode()


@pytest.mark.django_db
def test_condorcet_section_renders_without_data(client):
    period = make_period_open()
    make_candidate(period, "Alpha")
    body = _body(client.get(_url(period)))
    assert "Analyse Condorcet" in body


@pytest.mark.django_db
def test_condorcet_winner_from_irv_rankings(client):
    period = make_period_open()
    alpha = make_candidate(period, "Alpha")
    bravo = make_candidate(period, "Bravo")
    charlie = make_candidate(period, "Charlie")

    # All three rank Alpha #1: Alpha beats everyone head-to-head.
    for _ in range(3):
        p = make_participant(period)
        submit_ballot(
            period, p, "irv", "single",
            {"rankings": {
                str(alpha.id): 1,
                str(bravo.id): 2,
                str(charlie.id): 3,
            }},
        )
    body = _body(client.get(_url(period)))
    assert "Vainqueur de Condorcet" in body
    assert alpha.display_name in body


@pytest.mark.django_db
def test_condorcet_cycle_predicted(client):
    """A Condorcet paradox: cyclic majority has no Condorcet winner."""
    period = make_period_open()
    alpha = make_candidate(period, "Alpha")
    bravo = make_candidate(period, "Bravo")
    charlie = make_candidate(period, "Charlie")

    ballots = [
        {str(alpha.id): 1, str(bravo.id): 2, str(charlie.id): 3},
        {str(bravo.id): 1, str(charlie.id): 2, str(alpha.id): 3},
        {str(charlie.id): 1, str(alpha.id): 2, str(bravo.id): 3},
    ]
    for ballot in ballots:
        submit_ballot(period, make_participant(period), "irv", "single", {"rankings": ballot})

    body = _body(client.get(_url(period)))
    assert "cycle de majorité" in body
    assert "Vainqueur de Condorcet" not in body


@pytest.mark.django_db
def test_condorcet_ignores_unranked_candidates(client):
    """An unranked candidate must not be inferred above/below anyone."""
    from apps.periods.views import _condorcet_summary

    period = VotingPeriod.objects.create(
        slug="cond-ignore", title="C", status="open"
    )
    alpha = make_candidate(period, "Alpha")
    make_candidate(period, "Bravo")
    submit_ballot(
        period, make_participant(period), "irv", "single",
        {"rankings": {str(alpha.id): 1}},
    )
    name_map = {str(c.id): c.display_name for c in period.candidates.all()}
    summary = _condorcet_summary(period, name_map)
    # Alpha-vs-Bravo pair has zero usable comparisons (Bravo never ranked).
    pair = next(row for row in summary["matrix"] if row["b"] == "Bravo")
    assert pair["usable"] == 0


@pytest.mark.django_db
def test_condorcet_uses_irv_ballots_only(client):
    """Contradiction-proof: an alternative-method vote does not feed Condorcet."""
    from apps.periods.views import _condorcet_summary

    period = VotingPeriod.objects.create(
        slug="cond-src", title="C", status="open"
    )
    make_candidate(period, "Alpha")
    bravo = make_candidate(period, "Bravo")
    # A plurality vote for Bravo should NOT create a Condorcet preference.
    submit_ballot(
        period, make_participant(period), "plurality", "single",
        {"selected": str(bravo.id)},
    )
    name_map = {str(c.id): c.display_name for c in period.candidates.all()}
    summary = _condorcet_summary(period, name_map)
    assert summary["total_ballots"] == 0
    assert summary["winner"] is None
