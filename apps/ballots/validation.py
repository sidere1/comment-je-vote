"""Method-specific ballot validation (pure, no Django imports).

Given a submitted payload, validate it against the method's rules (tech
spec 4.7) and produce a normalized ``ValidatedBallot`` ready to be stored
as a ``Ballot`` + ``BallotEntry`` set.

Rules enforced here:
- plurality & two-round : exactly one ``selected`` candidate (two-round has
  **no** blank option).
- approval             : zero or more approved; zero approvals is an
  explicit blank outcome.
- irv                  : unique, positive ranks; gaps allowed; partial
  rankings allowed. An empty ranking without an explicit blank flag is
  rejected as *incomplete* (never silently a blank).
- score                : integer values within the configured scale; an
  un-scored candidate stays un-scored (never zero).
- majority_judgment    : grades must be in the configured ``grade_levels``;
  an un-graded candidate stays un-graded (never the lowest grade).

Blank vs incomplete stays distinguishable: an explicitly blank ballot is
marked ``is_blank=True`` with no entries; a partially filled form is valid
and *not* blank; an accidental empty form without a blank flag is rejected
(incomplete).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, Set

# Reused canonical method codes.
PLURALITY = "plurality"
APPROVAL = "approval"
IRV = "irv"
SCORE = "score"
MAJORITY_JUDGMENT = "majority_judgment"
TWO_ROUND = "two_round"

METHODS = (PLURALITY, APPROVAL, IRV, SCORE, MAJORITY_JUDGMENT, TWO_ROUND)


class BallotValidationError(ValueError):
    """Raised when a submitted payload violates method-specific rules."""

    def __init__(self, message: str, *, field: str | None = None, code: str = "invalid"):
        super().__init__(message)
        self.message = message
        self.field = field
        self.code = code

    def __str__(self) -> str:
        return self.message


@dataclass(frozen=True)
class ValidatedBallot:
    """Normalized, validated response ready for persistence.

    ``entries`` maps a candidate id string to the subset of fields
    (``selected``, ``approved``, ``rank``, ``score``, ``grade_code``) set for
    that candidate.
    """

    is_blank: bool
    entries: Dict[str, Dict[str, Any]] = field(default_factory=dict)


def validate(
    method_code: str,
    candidate_ids: Iterable[str],
    payload: Dict[str, Any],
    *,
    config: Dict[str, Any] | None = None,
) -> ValidatedBallot:
    """Validate ``payload`` for ``method_code`` against ``candidate_ids``.

    ``candidate_ids`` is the set of valid candidate identifiers for the
    period (as strings). ``config`` is the validated method configuration
    (used for score scale and MJ grade levels); defaults are applied when
    omitted.
    """
    if method_code not in METHODS:
        raise BallotValidationError(
            f"unsupported method: {method_code!r}", code="unknown_method"
        )
    cfg = config or {}
    known = {str(c) for c in candidate_ids}
    blank = bool(payload.get("blank", False))

    if method_code == PLURALITY:
        return _plurality(known, payload, blank)
    if method_code == APPROVAL:
        return _approval(known, payload)
    if method_code == IRV:
        return _irv(known, payload, blank)
    if method_code == SCORE:
        return _score(known, payload, blank, cfg)
    if method_code == MAJORITY_JUDGMENT:
        return _majority_judgment(known, payload, blank, cfg)
    # two_round
    return _two_round(known, payload)


def _check_known(known: Set[str], candidate: str, field: str) -> None:
    candidate = str(candidate)
    if candidate not in known:
        raise BallotValidationError(
            f"unknown candidate: {candidate}", field=field, code="unknown_candidate"
        )


def _plurality(known, payload, blank) -> ValidatedBallot:
    if blank:
        return ValidatedBallot(is_blank=True)
    selected = payload.get("selected")
    if selected is None:
        raise BallotValidationError(
            "plurality requires exactly one selected candidate",
            field="selected",
            code="incomplete",
        )
    _check_known(known, selected, "selected")
    return ValidatedBallot(is_blank=False, entries={str(selected): {"selected": True}})


def _approval(known, payload) -> ValidatedBallot:
    approved = payload.get("approved")
    if approved is None:
        raise BallotValidationError("approval payload missing 'approved'", field="approved")
    approved = list(approved)
    for cid in approved:
        _check_known(known, cid, "approved")
    if not approved:
        # Zero approvals is recorded as an explicit blank outcome.
        return ValidatedBallot(is_blank=True)
    entries = {str(cid): {"approved": True} for cid in approved}
    return ValidatedBallot(is_blank=False, entries=entries)


def _irv(known, payload, blank) -> ValidatedBallot:
    if blank:
        return ValidatedBallot(is_blank=True)
    rankings = payload.get("rankings") or {}
    if not rankings:
        raise BallotValidationError(
            "IRV requires at least one ranked candidate",
            field="rankings",
            code="incomplete",
        )
    ranks = [r for r in rankings.values() if r is not None]
    if any(
        not isinstance(r, int) or isinstance(r, bool) or r < 1 for r in ranks
    ):
        raise BallotValidationError(
            "IRV ranks must be positive integers", field="rankings", code="invalid_rank"
        )
    if len(set(ranks)) != len(ranks):
        raise BallotValidationError(
            "IRV ranks must be unique", field="rankings", code="duplicate_rank"
        )
    entries: Dict[str, Dict[str, Any]] = {}
    for cid, rank in rankings.items():
        _check_known(known, cid, "rankings")
        entries[str(cid)] = {"rank": int(rank)}
    return ValidatedBallot(is_blank=False, entries=entries)


def _score(known, payload, blank, cfg) -> ValidatedBallot:
    if blank:
        return ValidatedBallot(is_blank=True)
    scores = payload.get("scores") or {}
    if not scores:
        raise BallotValidationError(
            "score requires at least one scored candidate",
            field="scores",
            code="incomplete",
        )
    lo = int(cfg.get("scale_min", 0))
    hi = int(cfg.get("scale_max", 5))
    entries: Dict[str, Dict[str, Any]] = {}
    for cid, value in scores.items():
        _check_known(known, cid, "scores")
        if not isinstance(value, int) or isinstance(value, bool) or not (lo <= value <= hi):
            raise BallotValidationError(
                f"score must be an integer within {lo}..{hi}",
                field=cid,
                code="invalid_score",
            )
        entries[str(cid)] = {"score": int(value)}
    return ValidatedBallot(is_blank=False, entries=entries)


def _majority_judgment(known, payload, blank, cfg) -> ValidatedBallot:
    if blank:
        return ValidatedBallot(is_blank=True)
    grades = payload.get("grades") or {}
    if not grades:
        raise BallotValidationError(
            "majority_judgment requires at least one graded candidate",
            field="grades",
            code="incomplete",
        )
    levels = set(cfg.get("grade_levels", []))
    entries: Dict[str, Dict[str, Any]] = {}
    for cid, grade in grades.items():
        _check_known(known, cid, "grades")
        if grade not in levels:
            raise BallotValidationError(
                f"invalid grade: {grade!r}", field=cid, code="invalid_grade"
            )
        entries[str(cid)] = {"grade_code": grade}
    return ValidatedBallot(is_blank=False, entries=entries)


def _two_round(known, payload) -> ValidatedBallot:
    # No blank option for two-round (functional reference).
    selected = payload.get("selected")
    if selected is None:
        raise BallotValidationError(
            "two_round requires exactly one selected candidate (no blank option)",
            field="selected",
            code="incomplete",
        )
    _check_known(known, selected, "selected")
    return ValidatedBallot(is_blank=False, entries={str(selected): {"selected": True}})
