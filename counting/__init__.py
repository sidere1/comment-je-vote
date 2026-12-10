"""Pure counting engine.

This package MUST remain independent of Django: no model imports, no
database access, no network requests, no HTML. It implements the voting
methods as pure functions over canonical, validated inputs.

Modules:
- common.py
- plurality.py
- approval.py
- irv.py
- score.py
- majority_judgment.py
- condorcet.py
- two_round.py
- schemas.py
"""

from .approval import approval_count
from .condorcet import condorcet_count
from .irv import irv_count
from .majority_judgment import mj_count
from .plurality import plural_count
from .score import score_count
from .two_round import two_round_count

from .__version__ import VERSION

__all__ = [
    "approval_count",
    "condorcet_count",
    "irv_count",
    "mj_count",
    "plural_count",
    "score_count",
    "two_round_count",
    "VERSION",
]
