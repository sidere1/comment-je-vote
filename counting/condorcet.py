"""Condorcet pairwise analysis.

Condorcet is an *analysis* shown alongside results, not a separate voting
method. It compares candidates head-to-head using only the explicit
preferences that are derivable from the submitted ballots without any
assumption being made (see technical specification §4.6 and §7).

Preference derivation
---------------------
The engine takes ranked-preference ballots (an ordered sequence of
candidate IDs, best first). For a pair ``(A, B)`` a single ballot:
- counts A over B when A is ranked strictly above B,
- counts B over A when B is ranked strictly above A,
- otherwise (one or both candidates never ranked, or a blank ballot) it
  provides *no* usable comparison for that pair and is counted as
  incomparable.

Therefore a missing candidate is never inferred to be above or below
anything — an unranked candidate simply provides no pairwise information.

Winner / cycle
--------------
A candidate defeats another when it receives strictly more pairwise
preferences. The **Condorcet winner**, when one exists, defeats every
other candidate head-to-head. When none exists, the engine reports the
**top cycle** (the Smith set: the minimal group that beats everyone
outside it) and whether a majority cycle is present. It never silently
substitutes the winner of another method.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .schemas import CandidateID


@dataclass(frozen=True)
class PairwiseComparison:
    """Head-to-head result for one ordered pair of candidates."""

    candidate_a: CandidateID
    candidate_b: CandidateID
    a_over_b: int
    b_over_a: int
    # Ballots that could not establish a preference between the two.
    incomparable: int
    total_ballots: int

    @property
    def usable(self) -> int:
        """Ballots that expressed a strict preference for one candidate."""
        return self.a_over_b + self.b_over_a

    @property
    def covered(self) -> bool:
        """Whether any ballot established a preference for this pair."""
        return self.usable > 0

    @property
    def winner_of_pair(self) -> Optional[CandidateID]:
        """The pairwise winner, or None when the pair is tied."""
        if self.a_over_b > self.b_over_a:
            return self.candidate_a
        if self.b_over_a > self.a_over_b:
            return self.candidate_b
        return None


@dataclass(frozen=True)
class CondorcetResult:
    """Result of a Condorcet analysis."""

    candidates: Tuple[CandidateID, ...]
    # Each pair A<B (A before B alphabetically in the candidate order).
    matrix: Tuple[PairwiseComparison, ...]
    total_ballots: int
    blank_ballots: int
    # Candidate defeating every other head-to-head, or None.
    condorcet_winner: Optional[CandidateID]
    # The top cycle (Smith set), as an unordered set.
    smith_set: frozenset = frozenset()
    # Whether a strict majority cycle is present among candidates.
    has_majority_cycle: bool = False
    # Fraction of all candidate-pair/ballot slots that established a
    # preference (0.0 to 1.0). ``None`` when there is nothing to compare.
    coverage: Optional[float] = None
    # Total number of usable pairwise comparisons expressed.
    usable_comparisons: int = 0

    @property
    def winner(self) -> Optional[CandidateID]:
        """Alias for the Condorcet winner."""
        return self.condorcet_winner


def _defeats_map(
    pairs: List[PairwiseComparison],
) -> Dict[CandidateID, Set[CandidateID]]:
    """Strict-defeat relation: candidate -> candidates it beats head-to-head."""
    wins: Dict[CandidateID, Set[CandidateID]] = {}
    for p in pairs:
        wins.setdefault(p.candidate_a, set())
        wins.setdefault(p.candidate_b, set())
        if p.a_over_b > p.b_over_a:
            wins[p.candidate_a].add(p.candidate_b)
        elif p.b_over_a > p.a_over_b:
            wins[p.candidate_b].add(p.candidate_a)
    return wins


def _strongly_connected_components(
    candidates: Sequence[CandidateID],
    wins: Dict[CandidateID, Set[CandidateID]],
) -> List[Set[CandidateID]]:
    """Kosaraju SCCs of the strict-defeat digraph."""
    candidates = list(candidates)
    adj: Dict[CandidateID, List[CandidateID]] = {c: [] for c in candidates}
    radj: Dict[CandidateID, List[CandidateID]] = {c: [] for c in candidates}
    for c in candidates:
        for beaten in wins.get(c, ()):
            if beaten in adj:  # only link within the declared universe
                adj[c].append(beaten)
                radj[beaten].append(c)

    visited: Set[CandidateID] = set()
    order: List[CandidateID] = []

    def visit(node: CandidateID) -> None:
        if node in visited:
            return
        visited.add(node)
        for nxt in adj.get(node, ()):
            visit(nxt)
        order.append(node)

    for c in candidates:
        visit(c)

    visited.clear()
    components: List[Set[CandidateID]] = []

    def assign(node: CandidateID, comp: Set[CandidateID]) -> None:
        if node in visited:
            return
        visited.add(node)
        comp.add(node)
        for nxt in radj.get(node, ()):
            assign(nxt, comp)

    for c in reversed(order):
        if c not in visited:
            comp: Set[CandidateID] = set()
            assign(c, comp)
            components.append(comp)
    return components


def _smith_set(
    candidates: Sequence[CandidateID],
    wins: Dict[CandidateID, Set[CandidateID]],
) -> Set[CandidateID]:
    """The Smith set = union of source SCCs (no incoming defeat edge).

    When a Condorcet winner exists this is exactly ``{winner}``; otherwise
    it is the minimal top group that beats everyone outside itself.
    """
    components = _strongly_connected_components(candidates, wins)
    comp_of = {c: i for i, comp in enumerate(components) for c in comp}
    has_incoming_from_other = {i: False for i in range(len(components))}
    for i, comp in enumerate(components):
        for c in comp:
            for beaten in wins.get(c, ()):
                j = comp_of.get(beaten)
                if j is not None and j != i:
                    has_incoming_from_other[j] = True
    smith: Set[CandidateID] = set()
    for i, comp in enumerate(components):
        if not has_incoming_from_other[i]:
            smith.update(comp)
    return smith


def condorcet_count(
    ballots: Sequence[Sequence[CandidateID]],
    candidates: Optional[Sequence[CandidateID]] = None,
) -> CondorcetResult:
    """Analyze an election pairwise with ranked-preference ballots.

    Each ``ballot`` is an ordered sequence of candidate IDs, best first.
    Partial rankings are allowed; an empty sequence is a blank ballot and
    provides no pairwise information. ``candidates`` optionally supplies
    the full candidate universe (unranked candidates then appear with zero
    comparisons).
    """
    total_ballots = len(ballots)
    blank_ballots = sum(1 for b in ballots if not b)

    universe_set: Set[CandidateID] = {c for b in ballots for c in b}
    if candidates is not None:
        universe_set.update(candidates)
        universe: List[CandidateID] = list(candidates)
    else:
        universe = sorted(universe_set)

    # Rank positions per ballot (index 0 = best).
    ballots_ranks = [
        {candidate: rank for rank, candidate in enumerate(ballot)}
        for ballot in ballots
    ]

    matrix: List[PairwiseComparison] = []
    for a, b in combinations(universe, 2):
        a_over_b = 0
        b_over_a = 0
        for ranks in ballots_ranks:
            if a in ranks and b in ranks:
                if ranks[a] < ranks[b]:
                    a_over_b += 1
                else:
                    b_over_a += 1
        incomparable = total_ballots - (a_over_b + b_over_a)
        matrix.append(
            PairwiseComparison(
                candidate_a=a,
                candidate_b=b,
                a_over_b=a_over_b,
                b_over_a=b_over_a,
                incomparable=incomparable,
                total_ballots=total_ballots,
            )
        )

    wins = _defeats_map(matrix)

    # Strict Condorcet winner: strictly defeats every other candidate.
    universe_all = set(universe)
    condorcet_winner = next(
        (
            c
            for c in universe
            if wins.get(c, set()) == (universe_all - {c})
        ),
        None,
    )

    smith = _smith_set(universe, wins)

    num_pairs = len(matrix)
    usable = sum(p.usable for p in matrix)
    coverage: Optional[float]
    if num_pairs and total_ballots:
        coverage = usable / (num_pairs * total_ballots)
    else:
        coverage = None

    has_majority_cycle = any(len(comp) > 1 for comp in
                             _strongly_connected_components(universe, wins))

    return CondorcetResult(
        candidates=tuple(universe),
        matrix=tuple(matrix),
        total_ballots=total_ballots,
        blank_ballots=blank_ballots,
        condorcet_winner=condorcet_winner,
        smith_set=frozenset(smith),
        has_majority_cycle=has_majority_cycle,
        coverage=coverage,
        usable_comparisons=usable,
    )
