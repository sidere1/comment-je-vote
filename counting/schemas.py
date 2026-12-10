"""Canonical input/output types for the counting engine.

The counting engine MUST NOT depend on Django models. The application
service is responsible for converting submitted ballots into these
canonical representations before calling the counting functions.

A candidate is identified by an opaque, stable ``CandidateID`` (for
example, the ``PeriodCandidate`` primary key). The engine never resolves
this to display data.

Ballot representations intentionally distinguish:
- an explicit blank ballot,
- an empty selection of candidates,
- an unscored / ungraded entry,
- and never treat missing information as a value.

The result structures are frozen so they can be stored/compared/hashed
reproducibly and so the presentation layer cannot mutate counted data.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Union

# A stable identifier for a candidate within a set of results.
CandidateID = Union[int, str]
# A single-choice ballot: a candidate id, or None for an explicit blank.
# Exactly one candidate, or the blank option.
ChoiceBallot = Optional[CandidateID]
# An approval ballot: the set of approved candidate ids. Empty = explicit blank.
ApprovalBallot = Sequence[CandidateID]
# A majority-judgment grade code (an identifier within the configured scale).
GradeCode = Union[int, str]


@dataclass(frozen=True)
class CandidateCount:
    """The vote/point total for a single candidate."""

    candidate: CandidateID
    count: int
    # Percentage measured against a stated denominator. ``None`` when the
    # denominator is zero.
    percentage: Optional[float] = None


@dataclass(frozen=True)
class Ranking:
    """A ranking built from counts, grouping equal (tied) candidates.

    ``ordered_groups`` is a list of tie groups, best first. Within a group
    the candidates are equal. The flat ``rank`` of every entry is also
    materialised (1-based) for direct display.
    """

    ordered_groups: List[tuple[CandidateID, ...]]
    ties: bool = False

    @property
    def rank_of(self) -> dict[CandidateID, int]:
        """1-based ordinal per candidate (equal-ranked candidates share it)."""
        out: dict[CandidateID, int] = {}
        for position, group in enumerate(self.ordered_groups, start=1):
            for candidate in group:
                out[candidate] = position
        return out


# ---------------------------------------------------------------------------
# Nominal enumerations reused across methods
# ---------------------------------------------------------------------------

PluralityDenominator = "valid"  # non-blank ballots
ApprovalDenominator = "valid_non_blank_approval_ballots"
