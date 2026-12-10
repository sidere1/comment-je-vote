"""Public aggregated downloads (Phase E7).

The downloads expose only *aggregate, non-identifying* results — winner and
candidate counts per method — never any individual ballot, participant, or
voter-level data.
"""

import csv
import io
import json

import pytest
from django.core.cache import cache
from django.urls import reverse

from apps.ballots.services import submit_ballot
from apps.periods.models import VotingPeriod
from apps.results.services import refresh_period
from tests.results.conftest import make_candidate, make_participant

pytestmark = pytest.mark.django_db


def _populated_period():
    p = VotingPeriod.objects.create(
        slug="dl-period",
        title="Download period",
        status=VotingPeriod.Status.OPEN,
        first_round_threshold=1,
        alternative_publication_threshold=1,
    )
    alpha = make_candidate(p, "Alpha")
    bravo = make_candidate(p, "Bravo")
    submit_ballot(p, make_participant(p), "plurality", "single",
                  {"selected": str(alpha.id)})
    submit_ballot(p, make_participant(p), "plurality", "single",
                  {"selected": str(alpha.id)})
    submit_ballot(p, make_participant(p), "plurality", "single",
                  {"selected": str(bravo.id)})
    refresh_period(p, publish=True)
    return p


def _download(client, slug, fmt):
    cache.clear()
    url = reverse("periods:period_results_download", kwargs={"slug": slug})
    resp = client.get(url, {"format": fmt})
    assert resp.status_code == 200, resp.status_code
    return resp


def test_csv_download_aggregated_candidate_rows(client):
    _populated_period()
    resp = _download(client, "dl-period", "csv")
    assert resp["Content-Type"].startswith("text/csv")
    assert "attachment" in resp["Content-Disposition"]
    assert "results-dl-period.csv" in resp["Content-Disposition"]

    rows = list(csv.DictReader(io.StringIO(resp.content.decode())))
    assert rows, "CSV should contain rows"
    by = {(r["method_code"], r["candidate"]): r for r in rows}

    # Plurality aggregate: Alpha=2, Bravo=1 (only method that received ballots).
    assert by[("plurality", "Alpha")]["count"] == "2"
    assert by[("plurality", "Bravo")]["count"] == "1"
    assert by[("plurality", "Alpha")]["published"] == "True"
    assert by[("plurality", "Bravo")]["published"] == "True"


def test_csv_download_never_leaks_identifiers(client):
    _populated_period()
    resp = _download(client, "dl-period", "csv")
    body = resp.content.decode()
    # No participant/ballot/vote fields in the aggregate export.
    assert "participant" not in body.lower()
    assert "ballot" not in body.lower()
    assert "identity" not in body.lower()


def test_json_download_aggregated(client):
    _populated_period()
    resp = _download(client, "dl-period", "json")
    data = json.loads(resp.content.decode())
    assert isinstance(data, list)
    plurality = next(item for item in data if item["method_code"] == "plurality")
    assert plurality["winner"] == "Alpha"
    assert plurality["published"] is True
    by = {c["candidate"]: c for c in plurality["counts"]}
    assert by["Alpha"]["count"] == 2
    assert by["Bravo"]["count"] == 1


def test_json_download_has_no_individual_data(client):
    _populated_period()
    resp = _download(client, "dl-period", "json")
    body = resp.content.decode().lower()
    assert "participant" not in body
    assert "ballot" not in body


def test_download_404_when_nothing_published(client):
    p = VotingPeriod.objects.create(
        slug="empty-dl", title="Empty", status=VotingPeriod.Status.OPEN,
    )
    url = reverse("periods:period_results_download", kwargs={"slug": p.slug})
    resp = client.get(url, {"format": "csv"})
    assert resp.status_code == 404
