"""Majority-judgment (MJ) counting.

MJ compares candidates through the *majority gauge* — the successive
medians of each candidate's grade distribution — and explicitly NOT by
the average of grades. This module implements the reference successive
median algorithm of the project's stated reference library:

    https://github.com/MieuxVoter/majority-judgment-library-go
    (judgment/majorityjudgment.go, judgment/analysis.go, tally.go)

Median convention and comparison
--------------------------------
- Grades are an ordered scale; internally we order them from *worst* to
  *best* so that a higher grade index means a better grade (this matches
  the reference library's tally layout).
- The median uses the *low* median (``favor_contestation=True``), which
  is the standard MJ convention and resolves even-sized distributions by
  favouring the contestation (lower) side.
- The tie-break is the successive-median / majority-value procedure: at
  each step the current median grade is removed (regraded into the
  larger of its two flanking groups — adhesion above or contestation
  below), and the next median is observed. The candidate's majority
  value is the ordered sequence of ``(median_grade, adhesion_score)``
  pairs produced across the grade levels. Candidates are compared
  lexicographically on that value; the higher value ranks first.

Ungraded candidates
-------------------
A candidate a ballot does not grade stays *ungraded*. We never assign an
invented default grade (the project forbids inferring preferences not
explicitly expressed), so a candidate that received no grade at all has
no median and is ranked below every graded candidate. A blank ballot
(grades for nobody) is recorded separately and never enters the
distributions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from .schemas import CandidateID, GradeCode, Ranking

# One (median_grade_index, adhesion_score) element of a majority value.
MajorityValueElement = Tuple[int, int]
# The full majority value: a candidate's tie-break key.
MajorityValue = Tuple[MajorityValueElement, ...]


@dataclass(frozen=True)
class MJIteration:
    """One step of the successive-median (majority-gauge) trace.

    ``step`` is 1-based. ``median_index`` is the grade index (worst-first)
    holding the median before regrading. ``adhesion_score`` is the signed
    score appended to this step's majority value; ``second_median_index``
    is the larger flanking group's grade and ``second_sign`` records
    whether that group is adhesion (+1), contestation (−1) or absent (0).
    """

    step: int
    median_index: int
    second_median_index: int
    second_group_size: int
    second_sign: int
    adhesion_score: int


@dataclass(frozen=True)
class MJCandidateResult:
    """Per-candidate majority-judgment result."""

    candidate: CandidateID
    # Grade tally, from worst grade to best grade.
    tally: Tuple[int, ...]
    total: int
    # Index (worst-first) of the candidate's median grade, or None when the
    # candidate received no grade at all.
    median_index: Optional[int]
    # Grade code of the median grade (resolution needs ``grade_levels``).
    median_grade_code: Optional[GradeCode]
    # The full successive-median majority value; None when ungraded.
    majority_value: Optional[MajorityValue]
    # Successive-median trace for display (one element per grade level).
    trace: Tuple[MJIteration, ...] = field(default_factory=tuple)
    # True when this candidate received no grade from any ballot.
    ungraded: bool = False


@dataclass(frozen=True)
class MJResult:
    """Result of a majority-judgment count.

    ``ranking`` groups candidates with an equal majority value; within a
    group candidates are ranked equal. ``median_convention`` states the
    convention used for even-sized distributions.
    """

    candidates: List[MJCandidateResult]
    ranking: Ranking
    grade_levels: Tuple[GradeCode, ...]
    blank_ballots: int
    total_ballots: int
    median_convention: str = "low_median_favor_contestation"

    @property
    def winner(self) -> Optional[CandidateID]:
        """The top-ranked candidate, or None when nothing was graded."""
        if not self.ranking.ordered_groups:
            return None
        # No winner when every candidate is ungraded (nothing to judge).
        if all(c.ungraded for c in self.candidates):
            return None
        return self.ranking.ordered_groups[0][0]


def _regrade(tally: List[int], median_index: int, into_index: int) -> None:
    """Move all judgments from ``median_index`` into ``into_index``."""
    if median_index == into_index:
        return
    tally[into_index] += tally[median_index]
    tally[median_index] = 0


def _successive_median(
    tally: List[int], amount_of_grades: int, favor_contestation: bool
) -> Tuple[Optional[MajorityValue], List[MJIteration], int]:
    """Run the majority-gauge successive-median on one grade distribution.

    Returns ``(majority_value, trace, first_median_index)``. When the
    distribution is empty (``total == 0``) the majority value is ``None``
    and the median index is ``-1``.
    """
    total = sum(tally)
    if total == 0:
        return None, [], -1

    mutated = list(tally)
    value: List[MajorityValueElement] = []
    trace: List[MJIteration] = []
    first_median_index = -1

    adjusted_total = total - 1 if favor_contestation else total
    median_index = adjusted_total // 2

    for step in range(1, amount_of_grades + 1):
        # (Re)compute the running median on the (possibly regraded) tally.
        # We re-derive the median index from scratch each step because
        # regrading collapses the distribution; the index into the fixed
        # grade axis is what matters.
        start = 0
        cursor = 0
        contest_size = 0
        contest_grade = 0
        median_group = 0
        median_grade = 0
        adhesion_size = 0
        adhesion_grade = 0
        for gi, gt in enumerate(mutated):
            if gt == 0:
                continue
            start = cursor
            cursor += gt
            if start < median_index and cursor <= median_index:
                contest_size += gt
                contest_grade = gi
            elif start <= median_index < cursor:
                median_group = gt
                median_grade = gi
            elif start > median_index and median_index < cursor:
                adhesion_size += gt
                if adhesion_size == gt:  # first adhesion grade encountered
                    adhesion_grade = gi

        # Choose the larger flanking group as the second median group.
        contestation_is_bigger = adhesion_size < contest_size
        if favor_contestation:
            contestation_is_bigger = adhesion_size <= contest_size

        if contestation_is_bigger:
            second_grade = contest_grade
            second_size = contest_size
            second_sign = -1 if second_size > 0 else 0
        else:
            second_grade = adhesion_grade
            second_size = adhesion_size
            second_sign = 1 if second_size > 0 else 0

        adhesion_score = total
        if second_sign > 0:
            adhesion_score = total + second_size
        elif second_sign < 0:
            adhesion_score = total - second_size

        if step == 1:
            first_median_index = median_grade

        value.append((median_grade, adhesion_score))
        trace.append(
            MJIteration(
                step=step,
                median_index=median_grade,
                second_median_index=second_grade,
                second_group_size=second_size,
                second_sign=second_sign,
                adhesion_score=adhesion_score,
            )
        )

        _regrade(mutated, median_grade, second_grade)

    return tuple(value), trace, first_median_index


def mj_count(
    ballots: Sequence[Dict[CandidateID, GradeCode]],
    grade_levels: Sequence[GradeCode],
    *,
    candidates: Optional[Sequence[CandidateID]] = None,
    favor_contestation: bool = True,
) -> MJResult:
    """Count a majority-judgment election.

    Each ``ballot`` maps a candidate to a grade code from the configured
    scale. A grade code absent from a ballot is simply ungraded — never a
    default (and so never the lowest grade). An empty ballot (grades for
    nobody) is an explicit blank outcome and is counted separately.

    ``grade_levels`` is the ordered scale from *worst* to *best* (index 0
    = worst). Pass the configured grade codes in that order.

    ``candidates`` optionally supplies the full candidate universe so
    that candidates receiving no grade are reported explicitly (as
    ungraded) instead of being omitted.

    ``favor_contestation`` selects the low-median convention (default and
    standard MJ). Leave it as-is for real inputs; it is exposed for
    documentation and to validate the alternative convention.
    """
    total_ballots = len(ballots)
    levels = tuple(grade_levels)
    level_index = {g: i for i, g in enumerate(levels)}
    amount_of_grades = len(levels)

    # Gather grade counts per candidate, plus blank ballots.
    raw: Dict[CandidateID, List[int]] = {}
    blank_ballots = 0
    for ballot in ballots:
        if not ballot:
            blank_ballots += 1
            continue
        for candidate, grade in ballot.items():
            bucket = raw.setdefault(candidate, [0] * amount_of_grades)
            bucket[level_index[grade]] += 1

    universe = list(candidates) if candidates is not None else list(raw)
    results: List[MJCandidateResult] = []
    for candidate in universe:
        tally = raw.get(candidate)
        if tally is None:
            tally_norm: List[int] = [0] * amount_of_grades
            total = 0
            value, trace, first_median = None, (), -1
        else:
            tally_norm = tally
            total = sum(tally_norm)
            value, trace_list, first_median = _successive_median(
                tally_norm, amount_of_grades, favor_contestation
            )
            trace = tuple(trace_list)

        median_code = levels[first_median] if first_median >= 0 else None
        results.append(
            MJCandidateResult(
                candidate=candidate,
                tally=tuple(tally_norm),
                total=total,
                median_index=first_median if first_median >= 0 else None,
                median_grade_code=median_code,
                majority_value=value,
                trace=trace,
                ungraded=total == 0,
            )
        )

    ranking = _build_mj_ranking(results)
    return MJResult(
        candidates=results,
        ranking=ranking,
        grade_levels=levels,
        blank_ballots=blank_ballots,
        total_ballots=total_ballots,
    )


def _build_mj_ranking(results: List[MJCandidateResult]) -> Ranking:
    """Rank graded candidates by majority value, then ungraded last."""
    graded = [r for r in results if not r.ungraded]
    ungraded = [r for r in results if r.ungraded]

    # Higher majority value sorts first (lexicographic comparison).
    graded.sort(key=lambda r: r.majority_value, reverse=True)

    groups: List[Tuple[CandidateID, ...]] = []
    for result in graded:
        if groups and groups[-1] and _same_value(result, groups, graded):
            groups[-1] = groups[-1] + (result.candidate,)
        else:
            groups.append((result.candidate,))
    if ungraded:
        groups.append(tuple(r.candidate for r in ungraded))

    has_ties = any(len(group) > 1 for group in groups)
    return Ranking(ordered_groups=groups, ties=has_ties)


def _same_value(
    result: MJCandidateResult, groups: List[Tuple[CandidateID, ...]], graded: List[MJCandidateResult]
) -> bool:
    """True when ``result`` shares the majority value with the prior group."""
    leader = groups[-1][0]
    previous = next(r for r in graded if r.candidate == leader)
    return previous.majority_value == result.majority_value
