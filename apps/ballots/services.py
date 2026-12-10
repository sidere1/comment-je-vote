"""Ballot submission application service.

Persists a validated ``Ballot`` and its ``BallotEntry`` rows atomically,
enforcing:

- idempotency: retries carrying the same ``idempotency_key`` return the
  previously created ballot instead of duplicating it,
- one ballot per (participant, method, stage),
- the period is still accepting ballots,
- method-specific validity via ``apps.ballots.validation``,
- immutability: the public interface offers no way to edit a stored ballot.

Submitted ballots are stored in exactly the shape the ``counting``
translators read, so a stored ballot can later be translated back into the
engine's canonical inputs.
"""

from __future__ import annotations

from typing import Dict, Tuple, Any

from django.db import transaction

from apps.ballots.models import Ballot, BallotEntry
from apps.ballots.validation import ValidatedBallot, validate
from apps.ballots.translation import candidate_universe
from apps.counting.models import MethodConfiguration
from apps.counting.validation import normalise_configuration

# Default validation-schema version stamped on ballots created here.
VALIDATION_VERSION = "1.0.0"


class BallotSubmissionError(Exception):
    """Base error for the ballot submission service."""


class BallotAlreadySubmitted(BallotSubmissionError):
    """The (participant, method, stage) slot is already filled."""


class BallotSubmissionsClosed(BallotSubmissionError):
    """The period is not currently accepting ballots."""


def _resolve_config(period, method_code: str) -> Dict[str, Any]:
    obj = MethodConfiguration.objects.filter(
        period=period, method_code=method_code
    ).first()
    return normalise_configuration(method_code, obj.configuration if obj else {})


def submit_ballot(
    period,
    participant,
    method_code: str,
    stage_code: str,
    payload: Dict[str, Any],
    *,
    idempotency_key: str | None = None,
    validation_version: str = VALIDATION_VERSION,
) -> Tuple[Ballot, bool]:
    """Validate and persist one ballot.

    Returns ``(ballot, created)``. When ``created`` is False, ``ballot`` is
    the ballot produced by an earlier, identical retry (or the one already in
    the slot for this participant/method/stage).
    """
    if not period.is_accepting_new_ballots():
        raise BallotSubmissionsClosed(
            f"period {period.slug} is not accepting ballots"
        )

    # Idempotency: a retry of an already-created ballot returns it verbatim.
    if idempotency_key:
        existing = (
            Ballot.objects.filter(
                period=period,
                method_code=method_code,
                stage_code=stage_code,
                idempotency_key=idempotency_key,
            )
            .first()
        )
        if existing is not None:
            return existing, False

    # One ballot per participant / method / stage.
    existing_slot = (
        Ballot.objects.filter(
            period=period,
            participant=participant,
            method_code=method_code,
            stage_code=stage_code,
        )
        .first()
    )
    if existing_slot is not None:
        if idempotency_key and existing_slot.idempotency_key == idempotency_key:
            return existing_slot, False
        raise BallotAlreadySubmitted(
            f"already submitted a {method_code}/{stage_code} ballot"
        )

    config = _resolve_config(period, method_code)
    candidate_ids = set(candidate_universe(period))
    validated: ValidatedBallot = validate(
        method_code, candidate_ids, payload, config=config
    )

    with transaction.atomic():
        ballot = Ballot.objects.create(
            period=period,
            participant=participant,
            method_code=method_code,
            stage_code=stage_code,
            is_blank=validated.is_blank,
            validation_version=validation_version,
            idempotency_key=idempotency_key or "",
        )
        for candidate_id, fields in validated.entries.items():
            BallotEntry.objects.create(
                ballot=ballot,
                period_candidate_id=candidate_id,
                **fields,
            )
    return ballot, True
