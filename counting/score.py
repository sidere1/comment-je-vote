"""Score voting counting.

Each candidate receives a score within a configurable range (default
0-5). The result is the average of the valid scores each candidate
receives, accompanied by the number of scores taken into account.

An unscored candidate is NOT treated as zero. It simply contributes no
value to the average and its ``n_scores`` is 0. An entirely unscored
ballot (no score for any candidate) is an explicit blank outcome and is
recorded separately.

The ballot scale is part of the frozen configuration passed in; the
engine does not interpret the meaning of scores, only defines the
counting rule given already-validated values.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Mapping, Optional

from .common import build_ranking
from .schemas import CandidateCount, CandidateID, Ranking


@dataclass(frozen=True)
class ScoreCandidateResult:
    """Per-candidate score result."""

    candidate: CandidateID
    total: int
    n_scores: int
    # Average of the valid submitted scores; None when no score was given.
    average: Optional[float]


@dataclass(frozen=True)
class ScoreResult:
    """Result of a score count."""

    candidates: List[ScoreCandidateResult]
    winning_total: int
    blank_ballots: int
    total_ballots: int
    scale_min: int
    scale_max: int


def score_count(
    ballots: List[Mapping[CandidateID, int]],
    scale_min: int = 0,
    scale_max: int = 5,
    candidates: Optional[List[CandidateID]] = None,
) -> ScoreResult:
    """Count a score election.

    Each ballot maps a candidate to an already-validated score value.
    Candidates absent from a ballot are unscored. An empty/missing mapping
    is an explicit blank ballot and is counted apart from candidates.

    Pass the full candidate universe via ``candidates`` so that candidates
    who received no score are reported explicitly (``average=None``,
    ``height``, ``n_scores=0``) instead of being omitted.

    The ranking for score voting is by average, with candidates that
    received no score ranked below any scored candidate (their average is
    ``None``). Ties are handled by the shared ranking builder.
    """
    totals: Dict[CandidateID, int] = {}
    counts: Dict[CandidateID, int] = {}
    blank_ballots = 0

    for ballot in ballots:
        if not ballot:
            blank_ballots += 1
            continue
        for candidate, value in ballot.items():
            totals.setdefault(candidate, 0)
            counts.setdefault(candidate, 0)
            totals[candidate] += value
            counts[candidate] += 1

    universe = list(candidates) if candidates is not None else list(
        set(totals) | set(counts)
    )
    candidate_results: List[ScoreCandidateResult] = []
    for candidate in universe:
        n = counts.get(candidate, 0)
        total = totals.get(candidate, 0)
        average = round(total / n, 2) if n else None
        candidate_results.append(
            ScoreCandidateResult(
                candidate=candidate,
                total=total,
                n_scores=n,
                average=average,
            )
        )

    # Score ranking: by average descending, then by number of scores
    # descending; unscored candidates sort last.
    ranked = sorted(
        candidate_results,
        key=lambda r: (r.average is None, -(r.average or 0), -r.n_scores),
    )
    winning_total = ranked[0].total if ranked else 0

    return ScoreResult(
        candidates=ranked,
        winning_total=winning_total,
        blank_ballots=blank_ballots,
        total_ballots=len(ballots),
        scale_min=scale_min,
        scale_max=scale_max,
    )
