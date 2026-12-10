"""Tests for Phase C3b anonymous demographics questionnaire.

Verifies a response is stored with the demographic attributes and that no
linkage fields (participant, ballot, session) exist on or are populated for
a demographic response.
"""

import pytest

from apps.demographics.models import DemographicResponse
from tests.results.conftest import make_period

pytestmark = pytest.mark.django_db


def _url(period, lang="fr"):
    return f"/{lang}/{period.slug}/demographics/"


def _populate_all(period):
    """A fully-filled response via the public anonymous POST endpoint."""
    return {
        "age_group": "25_34",
        "region_code": "ile-de-france",
        "gender": "woman",
    }


def test_anonymous_response_stored_no_linkage(client):
    period = make_period()
    response = client.post(_url(period), _populate_all(period))
    assert response.status_code == 302

    row = DemographicResponse.objects.get()
    assert row.age_group == "25_34"
    assert row.region_code == "ile-de-france"
    assert row.gender == "woman"

    # No linkage columns exist at all.
    field_names = {f.name for f in DemographicResponse._meta.fields}
    assert not field_names & {
        "participant",
        "participant_id",
        "ballot",
        "ballot_id",
        "session",
        "session_key",
        "email",
        "period",
        "period_id",
    }


def test_all_optional_prefer_not_to_say(client):
    period = make_period()
    response = client.post(
        _url(period),
        {"age_group": "", "region_code": "", "gender": ""},
    )
    assert response.status_code == 302
    row = DemographicResponse.objects.get()
    assert row.age_group == ""
    assert row.region_code == ""
    assert row.gender == ""

    # 'prefer not to say' is expressed by an empty selection; ensure the
    # choice exists on the form.
    from apps.demographics.forms import DemographicsForm

    form = DemographicsForm()
    assert "" in dict(form.fields["age_group"].choices)


def test_get_does_not_create_response(client):
    period = make_period()
    response = client.get(_url(period))
    assert response.status_code == 302
    assert DemographicResponse.objects.count() == 0


def test_period_page_renders_demographics_form_after_voting(client):
    period = make_period()
    response = client.get(f"/fr/{period.slug}/", {"voted": 1})
    assert response.status_code == 200
    body = response.content.decode()
    assert "demographics/" in body
    assert "age_group" in body or "Tranche" in body
