"""Tests for method configuration validation (``apps.counting.validation``).

These helpers are pure and need no database.
"""

import pytest

from apps.counting.validation import (
    ConfigurationError,
    default_configuration,
    normalise_configuration,
    SCORE,
    MAJORITY_JUDGMENT,
    TWO_ROUND,
)


def test_default_configurations_are_valid():
    for method in ["plurality", "approval", "irv", SCORE, MAJORITY_JUDGMENT, TWO_ROUND]:
        normalise_configuration(method, default_configuration(method))


def test_default_mj_grade_order_is_worst_to_best():
    cfg = default_configuration(MAJORITY_JUDGMENT)
    assert cfg["grade_levels"] == ["reject", "poor", "fair", "good", "excellent"]


def test_score_scale_range_enforced():
    with pytest.raises(ConfigurationError):
        normalise_configuration(SCORE, {"scale_min": 7, "scale_max": 3})


def test_unknown_keys_rejected():
    with pytest.raises(ConfigurationError):
        normalise_configuration(SCORE, {"scale_min": 0, "scale_max": 5, "unexpected": 1})


def test_missing_keys_get_defaults():
    cfg = normalise_configuration(SCORE, {})
    assert cfg["scale_min"] == 0 and cfg["scale_max"] == 5


def test_duplicate_mj_grade_rejected():
    with pytest.raises(ConfigurationError):
        normalise_configuration(MAJORITY_JUDGMENT, {"grade_levels": ["a", "a", "b"]})


def test_empty_mj_grade_list_rejected():
    with pytest.raises(ConfigurationError):
        normalise_configuration(MAJORITY_JUDGMENT, {"grade_levels": []})


def test_mj_grade_codes_must_be_strings():
    with pytest.raises(ConfigurationError):
        normalise_configuration(MAJORITY_JUDGMENT, {"grade_levels": [1, 2, 3]})


def test_tie_handling_validated():
    with pytest.raises(ConfigurationError):
        normalise_configuration("plurality", {"tie_handling": "random"})


def test_two_round_places_must_be_positive():
    with pytest.raises(ConfigurationError):
        normalise_configuration(TWO_ROUND, {"qualifying_places": 0})


def test_unknown_method_rejected():
    with pytest.raises(ConfigurationError):
        normalise_configuration("condor", {})
