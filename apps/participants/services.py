"""Participants scoped to a voting period, bound to the user's session.

A participant is a pseudonymous identity (UUID only, no PII) valid for one
voting period. The service binds it to the visitor's Django session so the
same identity can vote across every method and round within that period
without logging in.
"""

from __future__ import annotations

from datetime import timedelta

from django.utils import timezone

from apps.participants.models import (
    DEFAULT_SESSION_TTL,
    Participant,
)

_SESSION_PREFIX = "cjv_participant"


def _session_key(period) -> str:
    return f"{_SESSION_PREFIX}:{period.pk}"


def current_participant(period, request) -> Participant | None:
    """The period-scoped participant bound to ``request``'s session, or None."""
    pk = request.session.get(_session_key(period))
    if not pk:
        return None
    try:
        return Participant.objects.get(pk=pk, period=period)
    except Participant.DoesNotExist:
        return None


def create_participant(period, request) -> Participant:
    """Create a fresh pseudonymous participant and bind it to the session."""
    now = timezone.now()
    participant = Participant.objects.create(
        period=period,
        last_activity_at=now,
        session_expires_at=now + timedelta(seconds=DEFAULT_SESSION_TTL),
    )
    request.session[_session_key(period)] = str(participant.pk)
    return participant


def obtain_participant(period, request) -> Participant:
    """Return the visitor's valid participant for the period, creating one
    (and a new identity) if none exists or the existing one has expired."""
    participant = current_participant(period, request)
    if participant is not None and participant.is_session_valid():
        return participant
    return create_participant(period, request)
