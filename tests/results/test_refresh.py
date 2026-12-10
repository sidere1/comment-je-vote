"""Tests for debounced result refresh and the recount command (B1).

Covers ``refresh_run`` reuse-on-unchanged / new-run-on-change and
publish-once idempotence, the ``recount_periods`` ``--dry-run`` (writes
nothing), and the results page debounce so repeated GETs are stable.
"""

import pytest
from django.core.cache import cache
from django.core.management import call_command

from apps.results.models import CalculationRun
from apps.results.services import refresh_run
from tests.results.conftest import (
    make_candidate,
    make_participant,
    make_period,
    submit,
)


def _url(period):
    return f"/fr/{period.slug}/results/"


def _body(response):
    return response.content.decode()


@pytest.mark.django_db
def test_refresh_run_reuses_latest_when_unchanged():
    period = make_period()
    a = make_candidate(period, "Alpha")
    submit(period, make_participant(period), "plurality", entries=[{"pc": a, "selected": True}])

    run1 = refresh_run(period, "plurality")
    run2 = refresh_run(period, "plurality")
    assert run1.pk == run2.pk  # no write churn on identical input
    assert (
        CalculationRun.objects.filter(period=period, method_code="plurality").count()
        == 1
    )


@pytest.mark.django_db
def test_refresh_run_creates_new_run_when_input_changes():
    period = make_period()
    a = make_candidate(period, "Alpha")
    submit(period, make_participant(period), "plurality", entries=[{"pc": a, "selected": True}])
    run1 = refresh_run(period, "plurality")

    # A second ballot changes the input fingerprint -> new immutable run.
    submit(period, make_participant(period), "plurality", entries=[{"pc": a, "selected": True}])
    run2 = refresh_run(period, "plurality")
    assert run2.pk != run1.pk
    assert (
        CalculationRun.objects.filter(period=period, method_code="plurality").count()
        == 2
    )


@pytest.mark.django_db
def test_refresh_run_publishes_once_when_ready():
    period = make_period()  # publication thresholds default to 1
    a = make_candidate(period, "Alpha")
    submit(period, make_participant(period), "approval", entries=[{"pc": a, "approved": True}])

    run1 = refresh_run(period, "approval", publish=True)
    assert run1.is_published is True
    assert run1.published_at is not None

    # Unchanged rerun is idempotent: same run, still published, no duplicate.
    run2 = refresh_run(period, "approval", publish=True)
    assert run2.pk == run1.pk
    assert CalculationRun.objects.filter(period=period, method_code="approval").count() == 1


@pytest.mark.django_db
def test_recount_periods_dry_run_writes_nothing():
    period = make_period()
    a = make_candidate(period, "Alpha")
    submit(period, make_participant(period), "plurality", entries=[{"pc": a, "selected": True}])

    call_command("recount_periods", "--dry-run")
    assert CalculationRun.objects.count() == 0


@pytest.mark.django_db
def test_results_get_debounce_blocks_recount_within_window(client):
    period = make_period()
    a = make_candidate(period, "Alpha")
    submit(period, make_participant(period), "plurality", entries=[{"pc": a, "selected": True}])

    cache_key = f"results:refresh:{period.slug}"
    cache.delete(cache_key)
    client.get(_url(period))
    first_count = CalculationRun.objects.filter(period=period).count()
    assert first_count >= 1

    # A new ballot arrives, but the debounce window is still active.
    submit(period, make_participant(period), "plurality", entries=[{"pc": a, "selected": True}])
    client.get(_url(period))
    assert CalculationRun.objects.filter(period=period).count() == first_count

    # Debounce expires -> a later GET recounts to pick up the new ballot.
    cache.delete(cache_key)
    client.get(_url(period))
    assert CalculationRun.objects.filter(period=period).count() > first_count


@pytest.mark.django_db
def test_results_repro_panel_marks_provisional_below_threshold(client, settings):
    period = make_period()
    settings.RESULTS_REFRESH_SECONDS = 0  # force a recount every GET
    make_candidate(period, "Alpha")

    body = _body(client.get(_url(period)))
    # No ballots -> below threshold -> provisional, not published.
    assert "Résultat provisoire" in body
    assert "Résultat publié" not in body

@pytest.mark.django_db
def test_results_repro_panel_shows_metadata_when_published(client, settings):
    period = make_period()
    settings.RESULTS_REFRESH_SECONDS = 0  # force a recount every GET
    a = make_candidate(period, "Alpha")
    submit(period, make_participant(period), "plurality", entries=[{"pc": a, "selected": True}])

    client.get(_url(period))
    plurality = CalculationRun.objects.get(period=period, method_code="plurality")
    # One valid plurality ballot meets the default threshold -> published.
    assert plurality.is_published is True

    body = _body(client.get(_url(period)))
    assert "Résultat publié" in body
    assert "Version de l'algorithme" in body

