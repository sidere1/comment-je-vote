"""Factories for the period view tests."""

import uuid

import pytest
from apps.candidates.models import Candidate, PeriodCandidate
from apps.periods.models import VotingPeriod

pytestmark = pytest.mark.django_db


def make_period_open(slug=None):
    slug = slug or f"view-period-{uuid.uuid4().hex[:8]}"
    return VotingPeriod.objects.create(
        slug=slug, title=f"Period {slug}", status=VotingPeriod.Status.OPEN
    )


def make_candidate(period, display_name=None):
    display_name = display_name or f"Cand {uuid.uuid4().hex[:6]}"
    candidate = Candidate.objects.create(
        internal_reference=f"ref-{uuid.uuid4().hex[:12]}"
    )
    return PeriodCandidate.objects.create(
        period=period,
        candidate=candidate,
        display_name=display_name,
        surname_sort_key=display_name.lower(),
        status=PeriodCandidate.Status.ACTIVE,
    )
