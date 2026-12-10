"""Translate stored ballots into the counting engine's canonical inputs.

The pure ``counting`` package must never import Django models. This module
is the application-service bridge that:

- loads the immutable ``Ballot`` / ``BallotEntry`` rows for one
  (period, method, stage),
- resolves ``PeriodCandidate`` primary keys into stable ``CandidateID``
  strings,
- builds the canonical ballot representation for each method,
- and reports reproducible statistics (explicit blank vs. incomplete vs.
  invalid) so blank and incomplete responses stay distinguishable even
  where a method's canonical type cannot natively express the difference.

Canonical representations per method (matching the counting engine):

- plurality : ``Optional[CandidateID]``  (``None`` = blank)
- approval  : ``Sequence[CandidateID]``  (empty = blank)
- irv       : ``Sequence[CandidateID]``  best-first; partial allowed
- condorcet : ``Sequence[CandidateID]``  best-first; partial allowed
- score     : ``Mapping[CandidateID, int]`` (unscored = absent; empty = blank)
- majority_judgment : ``Mapping[CandidateID, GradeCode]`` (ungraded = absent)
- two_round : ``CandidateID`` per ballot; **no blank option**

Blank vs incomplete:
- an explicitly blank ballot is always represented canonically as the
  "empty"/blank form and counted as ``explicit_blank``;
- a non-blank ballot that nevertheless carries no usable response is
  represented in the empty/blank canonical form (so the engine never
  invents a vote) but tallied under ``incomplete`` in ``stats``;
- the statistics are part of the input fingerprint, so a run with blanks
  is never confused with a run with the same shape but incomplete ballots.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Callable, Dict, List, Sequence

from apps.ballots.models import Ballot, StageCode

# Reused canonical method codes (independent of the model choices).
PLURALITY = "plurality"
APPROVAL = "approval"
IRV = "irv"
CONDORCET = "condorcet"
SCORE = "score"
MAJORITY_JUDGMENT = "majority_judgment"
TWO_ROUND = "two_round"

# Methods whose ballots are ranked preference sequences (best first).
_RANKED_METHODS = frozenset({IRV, CONDORCET, TWO_ROUND})


class TranslationError(ValueError):
    """Raised when ballots cannot be translated for a method."""


@dataclass(frozen=True)
class TranslationResult:
    """Canonical ballots plus reproducible context for one stage."""

    method_code: str
    stage_code: str
    # Canonical inputs ready to hand to the counting function (candidates
    # are supplied separately).
    ballots: List[Any]
    # Ordered candidate universe (CandidateID strings).
    candidates: List[str]
    # Reproducible statistics: explicit_blank / valid / incomplete / invalid.
    stats: Dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        out = asdict(self)
        out["ballots"] = _json_safe(out["ballots"])
        return out


def candidate_universe(period, statuses: Sequence[str] = ("active",)) -> List[str]:
    """Ordered, stable candidate universe for the period (active by default).

    Uses the immutable ``PeriodCandidate`` snapshot only. The order is
    determined by stable display fields so a recorded input fingerprint can
    be recomputed exactly.
    """
    from apps.candidates.models import PeriodCandidate

    qs = PeriodCandidate.objects.filter(period=period).order_by(
        "surname_sort_key", "display_name", "id"
    )
    return [str(pc.id) for pc in qs if pc.status in statuses]


def translate(
    period, method_code: str, stage_code: str = StageCode.SINGLE, *, statuses=("active",)
) -> TranslationResult:
    """Translate stored ballots for one (period, method, stage)."""
    translator_factory = _TRANSLATORS.get(method_code)
    if translator_factory is None:
        raise TranslationError(f"no translator for method {method_code!r}")

    universe = candidate_universe(period, statuses=statuses)
    ballots_qs = (
        Ballot.objects.filter(
            period=period, method_code=method_code, stage_code=stage_code
        )
        .prefetch_related("entries__period_candidate")
        .order_by("submitted_at", "id")
    )
    return translator_factory(ballots_qs, universe, method_code, stage_code)


# ---------------------------------------------------------------------------
# Per-method translators
# ---------------------------------------------------------------------------

STATS_KEYS = ("explicit_blank", "valid", "incomplete", "invalid")


def _base_stats() -> Dict[str, int]:
    return {k: 0 for k in STATS_KEYS}


def _make(method_code: str, stage_code: str, universe: List[str], ballots: List[Any], stats: Dict[str, int]) -> TranslationResult:
    return TranslationResult(
        method_code=method_code,
        stage_code=stage_code,
        ballots=ballots,
        candidates=universe,
        stats=stats,
    )


def _plural(ballots_qs, universe, method_code, stage_code) -> TranslationResult:
    ballots: List[Any] = []
    stats = _base_stats()
    for ballot in ballots_qs:
        entries = list(ballot.entries.all())
        if ballot.is_blank:
            ballots.append(None)
            stats["explicit_blank"] += 1
            continue
        selected = [e for e in entries if e.selected]
        if len(selected) == 1:
            ballots.append(str(selected[0].period_candidate_id))
            stats["valid"] += 1
        elif len(selected) == 0:
            ballots.append(None)
            stats["incomplete"] += 1
        else:
            ballots.append(None)
            stats["invalid"] += 1
    return _make(method_code, stage_code, universe, ballots, stats)


def _approval(ballots_qs, universe, method_code, stage_code) -> TranslationResult:
    ballots: List[Any] = []
    stats = _base_stats()
    for ballot in ballots_qs:
        entries = list(ballot.entries.all())
        if ballot.is_blank:
            ballots.append([])
            stats["explicit_blank"] += 1
            continue
        approved = [str(e.period_candidate_id) for e in entries if e.approved]
        if approved:
            ballots.append(approved)
            stats["valid"] += 1
        else:
            ballots.append([])
            stats["incomplete"] += 1
    return _make(method_code, stage_code, universe, ballots, stats)


def _ranked(ballots_qs, universe, method_code, stage_code) -> TranslationResult:
    ballots: List[Any] = []
    stats = _base_stats()
    for ballot in ballots_qs:
        entries = list(ballot.entries.all())
        if ballot.is_blank:
            ballots.append([])
            stats["explicit_blank"] += 1
            continue
        ranked = sorted(
            (e for e in entries if e.rank is not None), key=lambda e: e.rank
        )
        seq = [str(e.period_candidate_id) for e in ranked]
        if seq:
            ballots.append(seq)
            stats["valid"] += 1
        else:
            ballots.append([])
            stats["incomplete"] += 1
    return _make(method_code, stage_code, universe, ballots, stats)


def _score(ballots_qs, universe, method_code, stage_code) -> TranslationResult:
    ballots: List[Any] = []
    stats = _base_stats()
    for ballot in ballots_qs:
        entries = list(ballot.entries.all())
        if ballot.is_blank:
            ballots.append({})
            stats["explicit_blank"] += 1
            continue
        scored = {
            str(e.period_candidate_id): e.score
            for e in entries
            if e.score is not None
        }
        if scored:
            ballots.append(scored)
            stats["valid"] += 1
        else:
            ballots.append({})
            stats["incomplete"] += 1
    return _make(method_code, stage_code, universe, ballots, stats)


def _mj(ballots_qs, universe, method_code, stage_code) -> TranslationResult:
    ballots: List[Any] = []
    stats = _base_stats()
    for ballot in ballots_qs:
        entries = list(ballot.entries.all())
        if ballot.is_blank:
            ballots.append({})
            stats["explicit_blank"] += 1
            continue
        graded = {
            str(e.period_candidate_id): e.grade_code
            for e in entries
            if e.grade_code
        }
        if graded:
            ballots.append(graded)
            stats["valid"] += 1
        else:
            ballots.append({})
            stats["incomplete"] += 1
    return _make(method_code, stage_code, universe, ballots, stats)


def _two_round(ballots_qs, universe, method_code, stage_code) -> TranslationResult:
    """Two-round has **no blank option**: blank ballots are excluded entirely
    (counted as incomplete) so they never reach the counting function."""
    ballots: List[Any] = []
    stats = _base_stats()
    for ballot in ballots_qs:
        entries = list(ballot.entries.all())
        if ballot.is_blank:
            stats["incomplete"] += 1
            continue
        # Two-round is a single-choice ballot; the selected candidate is the
        # vote (matching ``validation._two_round`` which stores ``selected``).
        selected = [e for e in entries if e.selected]
        if len(selected) == 1:
            ballots.append(str(selected[0].period_candidate_id))
            stats["valid"] += 1
        else:
            stats["incomplete"] += 1
    return _make(method_code, stage_code, universe, ballots, stats)


_TRANSLATORS: Dict[str, Callable] = {
    PLURALITY: _plural,
    APPROVAL: _approval,
    IRV: _ranked,
    CONDORCET: _ranked,
    SCORE: _score,
    MAJORITY_JUDGMENT: _mj,
    TWO_ROUND: _two_round,
}


def _json_safe(obj: Any) -> Any:
    import uuid as _uuid

    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, _uuid.UUID):
        return str(obj)
    if isinstance(obj, dict):
        return {str(k): _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_safe(item) for item in obj]
    return str(obj)
