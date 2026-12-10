"""Instant-runoff voting (alternative vote) counting.

Rules implemented (from the technical specification):
- Each ballot ranks candidates in order of preference; partial rankings
  and an explicit "no further preference" option are allowed.
- Count each ballot for its highest-ranked *continuing* candidate.
- If a candidate receives more than half of the *active* votes, they win.
- Otherwise eliminate the candidate or candidates with the fewest votes
  (simultaneous elimination of tied last-place candidates).
- Transfer the affected ballots to their next-ranked continuing candidate.
- Exhausted ballots (no remaining preference listed) are set aside and
  excluded from subsequent active-vote totals.
- A single remaining candidate wins, even without an absolute majority of
  the original ballots.

The engine records each round's totals, eliminations, transfers and
exhausted ballots for a reproducible display trace.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Set, Tuple

from .schemas import CandidateID


@dataclass(frozen=True)
class IRVRound:
    """One IRV counting round."""

    round_number: int
    continuing: Tuple[CandidateID, ...]
    tally: Dict[CandidateID, int] = field(default_factory=dict)
    # Candidates eliminated at the end of this round (empty on the winning
    # round or when a terminal tie occurs).
    eliminated: Tuple[CandidateID, ...] = ()
    # (from_candidate, to_candidate) -> number of ballots transferred.
    transfers: Dict[Tuple[CandidateID, CandidateID], int] = field(
        default_factory=dict
    )
    # Ballots that became exhausted during this round.
    exhausted: int = 0
    active_votes: int = 0
    threshold: int = 0  # majority threshold: active_votes // 2 + 1


@dataclass(frozen=True)
class IRVResult:
    """Result of an IRV count."""

    winner: Optional[CandidateID]
    rounds: List[IRVRound]
    total_ballots: int
    exhausted_ballots: int
    terminal_tie: bool = False


def _current_choice(ballot: List[CandidateID], continuing: Set[CandidateID]):
    """Highest-ranked continuing candidate, or None when the ballot exhausts."""
    for candidate in ballot:
        if candidate in continuing:
            return candidate
    return None


def irv_count(
    ballots: Sequence[Sequence[CandidateID]],
    candidates: Optional[Sequence[CandidateID]] = None,
) -> IRVResult:
    """Count an IRV election.

    Each ``ballot`` is an ordered sequence of candidate IDs, best first.
    Partial rankings are allowed. A blank ballot is already represented as
    an empty sequence and contributes nothing.

    ``candidates`` optionally supplies the full candidate universe; when
    omitted it is derived from the ballots. Candidates that never appear
    are still eligible but start with zero votes.
    """
    total_ballots = len(ballots)

    # Candidate universe.
    universe_set: Set[CandidateID] = {c for b in ballots for c in b}
    if candidates is not None:
        universe_set.update(candidates)
        universe: List[CandidateID] = list(candidates)
    else:
        universe = sorted(universe_set)
    continuing: Set[CandidateID] = set(universe)

    if not continuing:
        return IRVResult(
            winner=None,
            rounds=[],
            total_ballots=total_ballots,
            exhausted_ballots=0,
            terminal_tie=False,
        )

    # Keep each ballot's remaining preference list. We strip preferences
    # once they are eliminated so that guesses are never inferred.
    live: List[List[CandidateID]] = [list(b) for b in ballots]
    rounds: List[IRVRound] = []
    exhausted_ballots = 0
    round_number = 0
    terminal_tie = False

    while True:
        round_number += 1

        # Tally active votes.
        tally: Dict[CandidateID, int] = defaultdict(int)
        for ballot in live:
            choice = _current_choice(ballot, continuing)
            if choice is not None:
                tally[choice] += 1

        active_votes = sum(tally.values())
        threshold = active_votes // 2 + 1 if active_votes else 0

        # Absolute majority of active votes wins.
        winner = next((c for c, v in tally.items() if v >= threshold), None)

        if winner is not None:
            rounds.append(
                IRVRound(
                    round_number=round_number,
                    continuing=tuple(c for c in universe if c in continuing),
                    tally=dict(tally),
                    active_votes=active_votes,
                    threshold=threshold,
                )
            )
            return IRVResult(
                winner=winner,
                rounds=rounds,
                total_ballots=total_ballots,
                exhausted_ballots=exhausted_ballots,
            )

        # No majority: eliminate the lowest-scoring candidate(s).
        if not tally:
            # No active votes left among continuing candidates.
            if len(continuing) <= 1:
                # Single remaining candidate (or none) wins trivially.
                winner = next(iter(continuing), None)
                rounds.append(
                    IRVRound(
                        round_number=round_number,
                        continuing=tuple(c for c in universe if c in continuing),
                        tally=dict(tally),
                        active_votes=0,
                        threshold=0,
                    )
                )
                return IRVResult(
                    winner=winner,
                    rounds=rounds,
                    total_ballots=total_ballots,
                    exhausted_ballots=exhausted_ballots,
                    terminal_tie=winner is None,
                )
            # More than one candidate remains but none has active ballots.
            # Repartition among remaining continuing candidates is
            # impossible, so this is a terminal tie.
            terminal_tie = True
            rounds.append(
                IRVRound(
                    round_number=round_number,
                    continuing=tuple(c for c in universe if c in continuing),
                    tally=dict(tally),
                    active_votes=0,
                    threshold=0,
                )
            )
            break

        min_votes = min(tally.values())
        eliminated = sorted(c for c, v in tally.items() if v == min_votes)
        remaining = continuing - set(eliminated)

        # Compute transfers from eliminated candidates.
        transfers: Dict[Tuple[CandidateID, CandidateID], int] = defaultdict(int)
        round_exhausted = 0
        for ballot in live:
            top = _current_choice(ballot, continuing)
            if top is None or top not in eliminated:
                continue
            target = _current_choice(ballot, remaining)
            if target is None:
                round_exhausted += 1
            else:
                transfers[(top, target)] += 1

        rounds.append(
            IRVRound(
                round_number=round_number,
                continuing=tuple(c for c in universe if c in continuing),
                tally=dict(tally),
                eliminated=tuple(eliminated),
                transfers=dict(transfers),
                exhausted=round_exhausted,
                active_votes=active_votes,
                threshold=threshold,
            )
        )

        # Apply elimination.
        continuing.difference_update(eliminated)
        exhausted_ballots += round_exhausted
        # Strip eliminated preferences so ballots point only at live
        # candidates on the next round.
        for ballot in live:
            ballot[:] = [c for c in ballot if c in continuing]

        if len(continuing) == 1:
            # Sole remaining candidate wins, even without an absolute
            # majority of the original ballots.
            sole_winner = next(iter(continuing))
            return IRVResult(
                winner=sole_winner,
                rounds=rounds,
                total_ballots=total_ballots,
                exhausted_ballots=exhausted_ballots,
            )

        if not continuing:
            # Nothing left to count; treat as a terminal tie with no winner.
            terminal_tie = True
            break

    return IRVResult(
        winner=None,
        rounds=rounds,
        total_ballots=total_ballots,
        exhausted_ballots=exhausted_ballots,
        terminal_tie=terminal_tie,
    )
