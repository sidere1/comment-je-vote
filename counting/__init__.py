"""Pure counting engine.

This package MUST remain independent of Django: no model imports, no
database access, no network requests, no HTML. It implements the voting
methods as pure functions over canonical, validated inputs.

Planned modules:
- common.py
- plurality.py          (implemented)
- approval.py           (implemented)
- irv.py                (planned)
- score.py              (planned)
- majority_judgment.py  (planned)
- condorcet.py          (planned)
- two_round.py          (planned)
- schemas.py
"""

from .approval import approval_count
from .condorcet import condorcet_count
from .irv import irv_count
from .majority_judgment import mj_count
from .plurality import plural_count
from .score import score_count

__all__ = [
    "approval_count",
    "condorcet_count",
    "irv_count",
    "mj_count",
    "plural_count",
    "score_count",
]
