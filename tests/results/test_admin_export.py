"""Tests for admin-only CSV/JSON exports (B2).

Verifies the admin export helpers produce parseable CSV and JSON documents
for ballots and calculation runs.
"""

import csv
import io
import json

import pytest

from apps.results.admin_export import (
    export_ballots_csv,
    export_ballots_json,
    export_runs_csv,
    export_runs_json,
)
from apps.results.models import CalculationRun
from apps.results.services import run_count
from tests.results.conftest import (
    make_candidate,
    make_participant,
    make_period,
    submit,
)


@pytest.mark.django_db
def test_export_runs_csv():
    period = make_period("export-csv")
    a = make_candidate(period, "Alpha")
    submit(period, make_participant(period), "plurality", entries=[{"pc": a, "selected": True}])
    run_count(period, "plurality")

    response = export_runs_csv(None, None, CalculationRun.objects.all())
    assert response["Content-Type"].startswith("text/csv")
    rows = list(csv.DictReader(io.StringIO(response.content.decode())))
    assert len(rows) == 1
    assert rows[0]["period"] == "export-csv"
    assert rows[0]["method_code"] == "plurality"

    exported = {r["method_code"] for r in rows}
    assert "plurality" in exported  # at least the plurality run is present


@pytest.mark.django_db
def test_export_runs_json_includes_result_payload():
    period = make_period("export-json")
    a = make_candidate(period, "Alpha")
    submit(period, make_participant(period), "plurality", entries=[{"pc": a, "selected": True}])
    run_count(period, "plurality")

    response = export_runs_json(None, None, CalculationRun.objects.all())
    data = json.loads(response.content.decode())
    runs = [r for r in data if r["method_code"] == "plurality"]
    assert runs
    assert "result" in runs[0]
    assert runs[0]["configuration_hash"]


@pytest.mark.django_db
def test_export_ballots_csv_lists_entries():
    period = make_period("ballots-csv")
    a = make_candidate(period, "Alpha")
    b = make_candidate(period, "Beta")
    submit(period, make_participant(period), "irv", entries=[
        {"pc": a, "rank": 1}, {"pc": b, "rank": 2},
    ])

    from apps.ballots.models import Ballot

    response = export_ballots_csv(None, None, Ballot.objects.all())
    rows = list(csv.DictReader(io.StringIO(response.content.decode())))
    assert len(rows) == 2  # one row per entry
    assert {r["candidate"] for r in rows} == {"Alpha", "Beta"}
    assert all(r["method_code"] == "irv" for r in rows)


@pytest.mark.django_db
def test_export_ballots_json_nests_entries():
    period = make_period("ballots-json")
    a = make_candidate(period, "Alpha")
    submit(period, make_participant(period), "approval", entries=[{"pc": a, "approved": True}])

    from apps.ballots.models import Ballot

    response = export_ballots_json(None, None, Ballot.objects.all())
    data = json.loads(response.content.decode())
    assert len(data) == 1
    assert data[0]["period"] == "ballots-json"
    assert data[0]["entries"][0]["approved"] is True
