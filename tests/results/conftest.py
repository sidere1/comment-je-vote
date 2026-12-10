"""Shared object factories for the results/translation tests.

Uses plain helpers (no factory library) to keep the suite dependency-free.
"""

import uuid

import pytest
from django.utils import timezone

from apps.ballots.models import Ballot, BallotEntry
from apps.candidates.models import Candidate, PeriodCandidate
from apps.participants.models import Participant
from apps.periods.models import VotingPeriod

pytestmark = pytest.mark.django_db


def make_period(slug=None):
    slug = slug or f"period-{uuid.uuid4().hex[:8]}"
    return VotingPeriod.objects.create(slug=slug, title=f"Period {slug}")


def make_candidate(period, display_name=None, ref=None):
    display_name = display_name or f"Cand {uuid.uuid4().hex[:6]}"
    ref = ref or f"ref-{uuid.uuid4().hex[:10]}"
    candidate = Candidate.objects.create(internal_reference=ref)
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


def submit(period, participant, method_code, stage_code="single", *, is_blank=False, entries=()):
    """Create a ballot plus its entries.

    ``entries`` is a list of dicts with keys (pc, selected, approved, rank,
    score, grade_code) where ``pc`` is a PeriodCandidate.
    """
    ballot = Ballot.objects.create(
        period=period,
        participant=participant,
        method_code=method_code,
        stage_code=stage_code,
        is_blank=is_blank,
    )
    for spec in entries:
        BallotEntry.objects.create(
            ballot=ballot,
            period_candidate=spec.get("pc"),
            selected=bool(spec.get("selected", False)),
            approved=bool(spec.get("approved", False)),
            rank=spec.get("rank"),
            score=spec.get("score"),
            grade_code=spec.get("grade_code"),
        )
    return ballot
