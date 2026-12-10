"""Method-specific configuration validation for ``MethodConfiguration``.

Each methods accepts an explicit, method-specific set of JSON settings
(score scale, majority-judgment grade order, tie-handling, availability,
algorithm version). Before a configuration is persisted and marked as
freezable it is validated and normalised through ``normalise_configuration``.

Validation is deliberately strict:
- unknown keys are rejected (the JSONB container must not become an
  unvalidated grab-bag),
- required method-specific settings must have the correct type,
- ``None`` / missing is distinct from an explicit value, and for score
  ``scale_min <= scale_max`` is enforced.

These helpers live in the ``countings`` app next to ``MethodConfiguration``
but do **not** import Django models, so they are pure and trivially testable.
"""

from __future__ import annotations

from typing import Any, Dict

# ---------------------------------------------------------------------------
# Method codes (kept independent of the Django choices for purity).
# ---------------------------------------------------------------------------

PLURALITY = "plurality"
APPROVAL = "approval"
IRV = "irv"
SCORE = "score"
MAJORITY_JUDGMENT = "majority_judgment"
TWO_ROUND = "two_round"

METHOD_CODES = (PLURALITY, APPROVAL, IRV, SCORE, MAJORITY_JUDGMENT, TWO_ROUND)

_METHOD_KEYS: Dict[str, set] = {
    PLURALITY: {"tie_handling"},
    APPROVAL: {"tie_handling"},
    IRV: {"tie_handling"},
    SCORE: {"scale_min", "scale_max", "tie_handling"},
    MAJORITY_JUDGMENT: {"grade_levels", "favor_contestation", "tie_handling"},
    TWO_ROUND: {"qualifying_places", "tie_handling"},
}

_TIE_HANDLINGS = {"shared", "greatest_legacy", "none"}


class ConfigurationError(ValueError):
    """Raised when a method configuration is invalid."""


def default_configuration(method_code: str) -> Dict[str, Any]:
    """Return the default validated configuration for ``method_code``."""
    if method_code == SCORE:
        return {"scale_min": 0, "scale_max": 5, "tie_handling": "shared"}
    if method_code == MAJORITY_JUDGMENT:
        # Ordered worst → best.
        return {
            "grade_levels": ["reject", "poor", "fair", "good", "excellent"],
            "favor_contestation": True,
            "tie_handling": "shared",
        }
    if method_code == TWO_ROUND:
        return {"qualifying_places": 2, "tie_handling": "shared"}
    # plurality, approval, irv
    return {"tie_handling": "shared"}


def normalise_configuration(
    method_code: str, data: Dict[str, Any]
) -> Dict[str, Any]:
    """Validate and normalise the JSON ``data`` for ``method_code``.

    Missing keys receive their default; unknown keys raise
    ``ConfigurationError``. Returns a new dict suitable for storage.
    """
    if method_code not in METHOD_CODES:
        raise ConfigurationError(f"unknown method code: {method_code!r}")

    allowed = _METHOD_KEYS[method_code]
    unknown = set(data) - allowed
    if unknown:
        raise ConfigurationError(
            f"unknown configuration keys for {method_code!r}: "
            f"{sorted(unknown)}"
        )

    defaults = default_configuration(method_code)
    merged = dict(defaults)
    merged.update(data)

    tie = merged.get("tie_handling")
    if tie not in _TIE_HANDLINGS:
        raise ConfigurationError(
            f"invalid tie_handling for {method_code!r}: {tie!r}"
        )

    if method_code == SCORE:
        lo, hi = merged["scale_min"], merged["scale_max"]
        if not isinstance(lo, int) or isinstance(lo, bool) or not isinstance(hi, int) or isinstance(hi, bool):
            raise ConfigurationError("score scale_min/scale_max must be integers")
        if lo > hi:
            raise ConfigurationError("score scale_min must be <= scale_max")

    if method_code == MAJORITY_JUDGMENT:
        levels = merged["grade_levels"]
        if not isinstance(levels, list) or not levels:
            raise ConfigurationError("majority_judgment grade_levels must be a non-empty list")
        seen: set = set()
        for code in levels:
            if not isinstance(code, str) or not code:
                raise ConfigurationError("grade_levels must be non-empty strings")
            if code in seen:
                raise ConfigurationError(f"duplicate grade code: {code!r}")
            seen.add(code)
        # Re-emit a clean list so the stored form is canonical.
        merged["grade_levels"] = list(levels)
        if "favor_contestation" in merged and not isinstance(
            merged["favor_contestation"], bool
        ):
            raise ConfigurationError("favor_contestation must be a boolean")

    if method_code == TWO_ROUND:
        places = merged["qualifying_places"]
        if not isinstance(places, int) or isinstance(places, bool) or places < 1:
            raise ConfigurationError("qualifying_places must be a positive integer")

    return merged
