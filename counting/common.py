"""Shared helpers for the counting engine."""

from __future__ import annotations

from collections import Counter
from typing import Iterable, List

from .schemas import CandidateCount, CandidateID, Ranking


def percentage(part: int, total: int) -> float:
    """Percentage of ``part`` measured against ``total``.

    Returns ``0.0`` when ``total`` is zero, to keep results well-defined
    (the caller decides whether a ``None`` percentage is more appropriate).
    """
    if total <= 0:
        return 0.0
    return round((part / total) * 100.0, 2)


def build_ranking(entries: Iterable[CandidateCount]) -> Ranking:
    """Build a tied ranking from candidate counts, best (highest) first.

    Candidates sharing an equal count form a single tie group. The returned
    ``Ranking`` preserves group equality for display.
    """
    by_count: dict[int, List[CandidateID]] = {}
    for entry in entries:
        by_count.setdefault(entry.count, []).append(entry.candidate)

    groups: List[tuple[CandidateID, ...]] = [
        tuple(sorted(by_count[count])) for count in sorted(by_count, reverse=True)
    ]
    has_ties = any(len(group) > 1 for group in groups)
    return Ranking(ordered_groups=groups, ties=has_ties)


def total_votes(counts: Iterable[CandidateCount]) -> int:
    """Sum of all candidate counts."""
    return sum(count.count for count in counts)


def counter_to_candidate_counts(counter: Counter) -> List[CandidateCount]:
    """Convert a Collections Counter to an ordered list of CandidateCount."""
    return [CandidateCount(candidate=c, count=n) for c, n in counter.items()]


# The public helpers this package exposes.
__all__ = [
    "percentage",
    "build_ranking",
    "total_votes",
    "counter_to_candidate_counts",
]
