"""Phase E6 — end-to-end smoke test (release gate).

Walks the full lifecycle for a single period in one scenario:

  period + candidate snapshots + method configs
    -> cast a ballot for every method (five single-stage + two-round with
       a round that opens a second stage at the first-round threshold)
    -> `recount_periods` (the publish path)
    -> GET the public results page
    -> assert winners / counts / publication state, and assert there is no
       pending migration drift.

Direct ``submit_ballot`` (the same authoritative service the web POST uses)
is used so the scenario is deterministic and server-side; the results-page
GET exercises the public rendering path.
"""

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.urls import reverse

from apps.ballots.services import submit_ballot
from apps.periods.models import VotingPeriod
from apps.results.models import CalculationRun
from tests.results.conftest import make_candidate, make_participant

pytestmark = pytest.mark.django_db


def _build_period():
    period = VotingPeriod.objects.create(
        slug=f"smoke-{__import__('uuid').uuid4().hex[:8]}",
        title="Smoke period",
        status=VotingPeriod.Status.OPEN,
        # Every method publishes from one valid ballot; the two-round
        # second stage opens after a single first-round ballot too.
        first_round_threshold=1,
        alternative_publication_threshold=1,
    )
    alpha = make_candidate(period, "Alpha")
    bravo = make_candidate(period, "Bravo")
    charlie = make_candidate(period, "Charlie")
    return period, alpha, bravo, charlie


def _cast_single_method_ballots(period, alpha, bravo, charlie):
    """A clear, configured scenario: Alpha wins every single-stage method.

    Plurality and approval use two voters each so the counts are non-trivial
    yet the winner stays unambiguous (Alpha).
    """
    submit_ballot(period, make_participant(period), "plurality", "single",
                  {"selected": str(alpha.id)})
    submit_ballot(period, make_participant(period), "plurality", "single",
                  {"selected": str(alpha.id)})
    submit_ballot(period, make_participant(period), "plurality", "single",
                  {"selected": str(bravo.id)})
    submit_ballot(period, make_participant(period), "approval", "single",
                  {"approved": [str(alpha.id), str(bravo.id)]})
    submit_ballot(period, make_participant(period), "approval", "single",
                  {"approved": [str(alpha.id)]})
    submit_ballot(period, make_participant(period), "irv", "single",
                  {"rankings": {str(alpha.id): 1, str(bravo.id): 2, str(charlie.id): 3}})
    submit_ballot(period, make_participant(period), "score", "single",
                  {"scores": {str(alpha.id): 5, str(bravo.id): 3}, "blank": False})
    submit_ballot(period, make_participant(period), "majority_judgment", "single",
                  {"grades": {str(alpha.id): "excellent", str(bravo.id): "good"},
                   "blank": False})


def _cast_two_round_ballots(period, alpha, bravo):
    # Round 1: two distinct first choices -> no absolute majority, exactly two
    # qualifiers (Alpha, Bravo). Round 2 opens (threshold=1).
    submit_ballot(period, make_participant(period), "two_round", "round_1",
                  {"selected": str(alpha.id)})
    submit_ballot(period, make_participant(period), "two_round", "round_1",
                  {"selected": str(bravo.id)})
    # Round 2 unbalances straight against Alpha -> Alpha wins clearly.
    submit_ballot(period, make_participant(period), "two_round", "round_2",
                  {"selected": str(alpha.id)})
    submit_ballot(period, make_participant(period), "two_round", "round_2",
                  {"selected": str(alpha.id)})
    submit_ballot(period, make_participant(period), "two_round", "round_2",
                  {"selected": str(bravo.id)})


RESULT_REFRESH = "results:refresh"


def test_end_to_end_full_lifecycle(client):
    cache.clear()
    period, alpha, bravo, charlie = _build_period()

    # Method configuration: leave defaults for every method (all enabled), so
    # this also checks the "no config rows needed" path. Assert all are on.
    codes = {"plurality", "approval", "irv", "score", "majority_judgment", "two_round"}
    from apps.results.publication import enabled_method_codes
    assert codes.issubset(set(enabled_method_codes(period)))

    # Cast every ballot.
    _cast_single_method_ballots(period, alpha, bravo, charlie)
    _cast_two_round_ballots(period, alpha, bravo)

    # Recount + publish (what the management command does).
    before = CalculationRun.objects.filter(period=period).count()
    call_command("recount_periods")
    assert CalculationRun.objects.filter(period=period).count() >= before + 6

    # Every enabled method has a published run.
    published = set(
        CalculationRun.objects.filter(period=period, is_published=True)
        .values_list("method_code", flat=True)
    )
    assert codes.issubset(published)

    # GET the public results page.
    cache.delete(f"{RESULT_REFRESH}:{period.slug}")
    url = reverse("periods:period_results", kwargs={"slug": period.slug})
    resp = client.get(url)
    assert resp.status_code == 200

    results = resp.context["results"]
    assert results is not None
    by_method = {r["method_code"]: r for r in results}

    # Two-round: winner Alpha in round 2; round 1 had no majority.
    tr = by_method["two_round"]
    assert tr["two_round"] is True
    assert tr["ready"] is True
    assert tr["published"] is True
    assert tr["first_round_winner"] is None
    assert tr["second_round_winner"] == "Alpha"
    assert tr["winner_name"] == "Alpha"
    assert set(tr["qualifiers"]) == {"Alpha", "Bravo"}
    assert tr["first_total"] == 2
    assert tr["second_total"] == 3

    # Single-stage methods: plurality, approval, irv, majority_judgment all
    # crown Alpha via winner_name. Score exposes no winner_name key (its
    # outcome has no top-level "winner"); assert it through its detail.
    for code in ("plurality", "approval", "irv", "majority_judgment"):
        r = by_method[code]
        assert r["winner_name"] == "Alpha", f"{code}: {r['winner_name']}"
        assert r["published"] is True

    score = by_method["score"]
    assert score["winner_name"] is None  # score has no winner_name key
    assert score["detail"]["candidates"][0]["name"] == "Alpha"
    assert score["detail"]["candidates"][0]["average"] == 5.0
    assert score["published"] is True

    # Plurality counts: Alpha=2, Bravo=1 (3 valid ballots total).
    assert by_method["plurality"]["valid_ballots"] == 3
    assert by_method["plurality"]["winner_name"] == "Alpha"
    counts_by_name = {c["name"]: c["count"] for c in by_method["plurality"]["counts"]}
    assert counts_by_name["Alpha"] == 2
    assert counts_by_name["Bravo"] == 1


def test_returned_run_is_immutable_after_publish(client):
    """After publish, a recount reuses the published run (no drift in history)."""
    cache.clear()
    period, alpha, bravo, charlie = _build_period()
    _cast_single_method_ballots(period, alpha, bravo, charlie)
    _cast_two_round_ballots(period, alpha, bravo)

    call_command("recount_periods")
    first = CalculationRun.objects.filter(period=period, method_code="plurality").count()

    # Re-running the publish path with unchanged inputs must NOT add a run.
    call_command("recount_periods")
    second = CalculationRun.objects.filter(period=period, method_code="plurality").count()
    assert second == first


def test_results_page_no_migration_drift():
    """The schema the suite migrated is identical to what makemigrations wants."""
    import io
    from django.core.management import call_command as cc

    out = io.StringIO()
    # --check --dry-run exits 0 with "No changes detected" when clean.
    cc("makemigrations", "--check", "--dry-run", stdout=out, stderr=out)
    assert "No changes detected" in out.getvalue() or ("Migrations for" not in out.getvalue())
