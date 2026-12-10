"""Tests for full result presentation (B3).

Covers the cross-method candidate comparison table and the per-method
detailed sections (IRV rounds, score averages, MJ grade distributions).
"""

import pytest
from django.core.cache import cache

from apps.ballots.services import submit_ballot
from tests.periods.conftest import make_candidate, make_period_open
from tests.ballots.conftest import make_participant


def _url(period):
    return f"/fr/{period.slug}/results/"


def _body(response):
    return response.content.decode()


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()


@pytest.mark.django_db
def test_cross_method_table_lists_candidates_and_marks_winners(client, settings):
    settings.RESULTS_REFRESH_SECONDS = 0
    period = make_period_open("xmethod")
    alpha = make_candidate(period, "Alpha")
    bravo = make_candidate(period, "Bravo")
    submit_ballot(period, make_participant(period), "plurality", "single",
                  {"selected": str(alpha.id)})
    submit_ballot(period, make_participant(period), "score", "single",
                  {"scores": {str(alpha.id): 5, str(bravo.id): 1}})

    body = _body(client.get(_url(period)))
    assert "Comparaison des modes de scrutin" in body
    assert "cross-method-table" in body
    assert "Alpha" in body and "Bravo" in body
    assert "cell-winner" in body  # at least one method marks its winner


@pytest.mark.django_db
def test_irv_rounds_detail_rendered(client, settings):
    settings.RESULTS_REFRESH_SECONDS = 0
    period = make_period_open("irv-detail")
    alpha = make_candidate(period, "Alpha")
    bravo = make_candidate(period, "Bravo")
    charlie = make_candidate(period, "Charlie")
    for _ in range(2):
        submit_ballot(period, make_participant(period), "irv", "single",
                      {"rankings": {str(alpha.id): 1, str(bravo.id): 2, str(charlie.id): 3}})
        submit_ballot(period, make_participant(period), "irv", "single",
                      {"rankings": {str(bravo.id): 1, str(alpha.id): 2, str(charlie.id): 3}})

    body = _body(client.get(_url(period)))
    assert "Décompte par tour (vote alternatif)" in body
    assert "Tour 1" in body
    # Charlie is eliminated in round 1 -> transfer/elimination shown.
    assert "Charlie" in body


@pytest.mark.django_db
def test_score_averages_detail_rendered(client, settings):
    settings.RESULTS_REFRESH_SECONDS = 0
    period = make_period_open("score-detail")
    alpha = make_candidate(period, "Alpha")
    submit_ballot(period, make_participant(period), "score", "single",
                  {"scores": {str(alpha.id): 5}})
    submit_ballot(period, make_participant(period), "score", "single",
                  {"scores": {str(alpha.id): 5}})

    body = _body(client.get(_url(period)))
    assert "Détail des scores" in body
    assert "Moyenne" in body
    assert "5.00" in body  # average of two 5s


@pytest.mark.django_db
def test_mj_grade_distribution_detail_rendered(client, settings):
    settings.RESULTS_REFRESH_SECONDS = 0
    period = make_period_open("mj-detail")
    alpha = make_candidate(period, "Alpha")
    bravo = make_candidate(period, "Bravo")
    for _ in range(2):
        submit_ballot(period, make_participant(period), "majority_judgment", "single",
                      {"grades": {str(alpha.id): "excellent", str(bravo.id): "reject"}})

    body = _body(client.get(_url(period)))
    assert "Distribution des mentions" in body
    assert "Mention majoritaire" in body
    assert "excellent" in body
