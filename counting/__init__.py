"""Pure counting engine.

This package MUST remain independent of Django: no model imports, no
database access, no network requests, no HTML. It implements the voting
methods as pure functions over canonical, validated inputs.

Modules are intentionally left empty for now; they will be filled
gradually. Planned modules:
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