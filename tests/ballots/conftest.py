"""Factories for the ballot submission-service tests."""

import uuid

import pytest
from django.utils import timezone

from apps.candidates.models import Candidate, PeriodCandidate
from apps.participants.models import Participant
from apps.periods.models import VotingPeriod

pytestmark = pytest.mark.django_db


def make_period(slug=None, *, status="open"):
    slug = slug or f"ballot-period-{uuid.uuid4().hex[:8]}"
    return VotingPeriod.objects.create(
        slug=slug, title=f"Period {slug}", status=status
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
    )


def make_participant(period):
    return Participant.objects.create(
        period=period,
        session_expires_at=timezone.now() + timezone.timedelta(days=30),
    )


def raw_ids(*period_candidates):
    """Map each PeriodCandidate to its string id."""
    return {c: str(c.id) for c in period_candidates}
