"""Serialize frozen counting-result dataclasses into JSON-safe dicts.

Each counting method returns a frozen dataclass result containing nested
dataclasses, tuples, tuple-keyed dicts and ``CandidateID`` values. This
module converts those into plain, JSON-serializable structures so they can
be stored on ``CalculationRun.result_payload``.

Some results expose derived `@property` values (e.g. ``winner``) that are
not dataclass fields; those are merged into the payload explicitly so the
stored snapshot carries the same convenience values the presentation layer
expects.

The serialization is deterministic, so a payload can be compared byte-for-
byte across runs that share an input and configuration fingerprint.
"""

from __future__ import annotations

import dataclasses
import uuid
from typing import Any, Dict, Optional

# Canonical method codes (kept independent of the model choices).
PLURALITY = "plurality"
APPROVAL = "approval"
IRV = "irv"
CONDORCET = "condorcet"
SCORE = "score"
MAJORITY_JUDGMENT = "majority_judgment"
TWO_ROUND = "two_round"

# Derived (non-field) convenience properties to include per method.
_DERIVED_OUTPUTS: Dict[str, tuple] = {
    PLURALITY: ("denominator",),
    APPROVAL: ("denominator",),
    MAJORITY_JUDGMENT: ("winner",),
    CONDORCET: ("winner",),
    TWO_ROUND: ("winner", "participation_change"),
}

_FROZEN_FROZENSET_EMPTY = frozenset()


def serialise_result(method_code: str, result: Optional[Any]) -> Dict[str, Any]:
    """Return a JSON-safe payload wrapping the method's counting result.

    ``result`` is ``None`` only for the degenerate two-round case (no first
    round ballots), which is stored as an explicit empty outcome.
    """
    outcome: Any = None if result is None else _dump(result)
    if result is not None:
        for name in _DERIVED_OUTPUTS.get(method_code, ()):
            value = getattr(result, name, None)
            outcome[name] = _dump(value)
    return {"method_code": method_code, "outcome": outcome}


def _dump(obj: Any) -> Any:
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return {
            field_.name: _dump(getattr(obj, field_.name))
            for field_ in dataclasses.fields(obj)
        }
    if isinstance(obj, dict):
        return {_key_to_str(k): _dump(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, frozenset)):
        return [_dump(item) for item in obj]
    if isinstance(obj, uuid.UUID):
        return str(obj)
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    return str(obj)


def _key_to_str(key: Any) -> str:
    if isinstance(key, str):
        return key
    if isinstance(key, (int, float, bool)) or key is None:
        return str(key)
    # Tuple key (e.g. an IRV transfer (from, to) -> count).
    return "|".join(str(part) for part in key)
