"""Counting runner.

Application service that turns stored ballots into a reproducible
``CalculationRun``:

1. load and validate the method configuration,
2. resolve the candidate universe and translate ballots into canonical
   counting inputs,
3. compute ``input_hash`` and ``configuration_hash``,
4. run the pure counting function at a pinned ``algorithm_version``,
5. serialise the result and store a **new** run (never overwriting an
   earlier one) with optional publication.

Reproducibility: identical inputs + configuration + algorithm version
produce an identical ``result_payload`` and identical fingerprints. A
correction to the algorithm bumps ``counting.VERSION``, which changes the
configuration fingerprint and therefore always yields a distinct run.
"""

from __future__ import annotations

from django.db import transaction
from django.utils import timezone

import counting
from apps.ballots.models import MethodCode, StageCode
from apps.ballots.translation import (
    APPROVAL,
    CONDORCET,
    IRV,
    MAJORITY_JUDGMENT,
    PLURALITY,
    SCORE,
    TWO_ROUND,
    TranslationResult,
    translate,
)
from apps.counting.models import MethodConfiguration
from apps.counting.validation import (
    ConfigurationError,
    normalise_configuration,
)
from apps.results.fingerprints import (
    configuration_fingerprint,
    input_fingerprint,
    sha256_text,
)
from apps.results.models import CalculationRun
from apps.results.publication import enabled_method_codes, method_is_ready_for_publication
from apps.results.serializers import serialise_result
from counting import (
    approval_count,
    condorcet_count,
    irv_count,
    mj_count,
    plural_count,
    score_count,
    two_round_count,
)

# Condorcet is available in the counting engine and the translator, but the
# persisted method codes (tech spec 4.4 and the model choices) enumerate only
# the six ballot-collecting methods, so it is not a runner target.

_SINGLE_STAGE = StageCode.SINGLE


def run_count(period, method_code: str, *, created_by=None, publish: bool = False) -> CalculationRun:
    """Count one method for a period and store a new reproducible run."""
    if method_code not in MethodCode.values:
        raise ValueError(f"unsupported method_code: {method_code!r}")
    version, config_hash, input_hash, cutoff, payload = _prepare(period, method_code)
    return _create_and_store(
        period, method_code, version, config_hash, input_hash,
        cutoff, payload, created_by=created_by, publish=publish,
    )


def refresh_run(period, method_code: str, *, created_by=None, publish: bool = False) -> CalculationRun:
    """Recount a method and return its current run, avoiding write-churn.

    Reuses the latest stored run when the computation is unchanged (same
    algorithm version, configuration and input hashes), otherwise stores a
    new immutable run. When ``publish`` and the method meets its publication
    threshold, the returned run is marked published.
    """
    if method_code not in MethodCode.values:
        raise ValueError(f"unsupported method_code: {method_code!r}")
    version, config_hash, input_hash, cutoff, payload = _prepare(period, method_code)

    latest = (
        CalculationRun.objects.filter(period=period, method_code=method_code)
        .order_by("-created_at")
        .first()
    )
    if (
        latest is not None
        and latest.algorithm_version == version
        and latest.configuration_hash == config_hash
        and latest.input_hash == input_hash
    ):
        run = latest
    else:
        run = _create_and_store(
            period, method_code, version, config_hash, input_hash,
            cutoff, payload, created_by=created_by, publish=False,
        )

    if publish and method_is_ready_for_publication(period, method_code) and not run.is_published:
        run = publish_calculation_run(run)
    return run


def refresh_period(period, *, created_by=None, publish: bool = False):
    """Recount every enabled method for a period.

    Returns the list of current runs, one per enabled method. With
    ``publish=True`` a run is published when its method meets the
    publication threshold; unchanged methods reuse their latest run.
    """
    return [
        refresh_run(period, code, created_by=created_by, publish=publish)
        for code in enabled_method_codes(period)
    ]


def _prepare(period, method_code):
    """Compute the reproducible artifacts for a method without storing.

    Returns ``(algorithm_version, config_hash, input_hash, cutoff, payload)``.
    """
    cfg = _get_configuration(period, method_code)
    config_norm = normalise_configuration(method_code, cfg.configuration or {})
    algorithm_version = cfg.algorithm_version or counting.VERSION
    config_hash = configuration_fingerprint(method_code, config_norm, algorithm_version)

    if method_code == TWO_ROUND:
        return _prepare_two_round(
            period, method_code, config_norm, config_hash, algorithm_version
        )

    source = method_code
    translation = translate(period, source, _SINGLE_STAGE)
    return _prepare_single(
        period, method_code, source, translation, config_norm,
        config_hash, algorithm_version,
    )


def _prepare_single(period, method_code, source, translation: TranslationResult, config_norm, config_hash, algorithm_version):
    input_hash = input_fingerprint(
        method_code, translation.stage_code, translation.ballots,
        translation.candidates, translation.stats,
    )
    result = _count_for(method_code, translation, config_norm)
    payload = serialise_result(method_code, result)
    cutoff = _input_cutoff(period, source, [translation.stage_code])
    return algorithm_version, config_hash, input_hash, cutoff, payload


def _prepare_two_round(period, method_code, config_norm, config_hash, algorithm_version):
    round_1 = translate(period, TWO_ROUND, StageCode.ROUND_1)
    round_2 = translate(period, TWO_ROUND, StageCode.ROUND_2)

    first_ballots = list(round_1.ballots)
    second_ballots = list(round_2.ballots)

    # Input fingerprint covers both stages so it uniquely pins the run.
    input_hash = sha256_text(
        {
            "method_code": method_code,
            "stage_code": [StageCode.ROUND_1, StageCode.ROUND_2],
            "first_ballots": first_ballots,
            "second_ballots": second_ballots,
            "candidates": round_1.candidates,
            "stats": {"round_1": round_1.stats, "round_2": round_2.stats},
        }
    )

    if first_ballots:
        result = two_round_count(
            first_ballots,
            second_ballots or None,
            candidates=list(round_1.candidates),
            qualifying_places=config_norm["qualifying_places"],
        )
        payload = serialise_result(TWO_ROUND, result)
    else:
        # No first-round ballots at all: store an explicitly empty outcome.
        payload = serialise_result(TWO_ROUND, None)

    cutoff = _input_cutoff(period, TWO_ROUND, [StageCode.ROUND_1, StageCode.ROUND_2])
    return algorithm_version, config_hash, input_hash, cutoff, payload


def _count_for(method_code: str, translation: TranslationResult, config_norm: dict):
    ballots = translation.ballots
    candidates = translation.candidates
    if method_code == PLURALITY:
        return plural_count(ballots)
    if method_code == APPROVAL:
        return approval_count(ballots)
    if method_code == IRV:
        return irv_count(ballots, candidates=candidates)
    if method_code == CONDORCET:
        return condorcet_count(ballots, candidates=candidates)
    if method_code == SCORE:
        return score_count(
            ballots,
            scale_min=config_norm["scale_min"],
            scale_max=config_norm["scale_max"],
            candidates=candidates,
        )
    if method_code == MAJORITY_JUDGMENT:
        return mj_count(
            ballots,
            config_norm["grade_levels"],
            candidates=candidates,
            favor_contestation=config_norm["favor_contestation"],
        )
    raise ConfigurationError(f"cannot count method {method_code!r}")


def _get_configuration(period, method_code) -> MethodConfiguration:
    """Return the method's configuration or create the default (unpersisted
    callers always have one after ``get_or_create``)."""
    cfg, _ = MethodConfiguration.objects.get_or_create(
        period=period, method_code=method_code, defaults={"enabled": True}
    )
    return cfg


def _input_cutoff(period, method_code, stage_codes) :
    from apps.ballots.models import Ballot
    latest = Ballot.objects.filter(
        period=period, method_code=method_code, stage_code__in=stage_codes
    )
    last = latest.order_by("-submitted_at").values_list("submitted_at", flat=True).first()
    return last if last is not None else timezone.now()


@transaction.atomic
def _create_and_store(period, method_code, algorithm_version, config_hash, input_hash, cutoff, payload, *, created_by, publish) -> CalculationRun:
    if publish:
        CalculationRun.objects.filter(period=period, method_code=method_code, is_published=True).update(is_published=False, published_at=None)
    return CalculationRun.objects.create(
        period=period,
        method_code=method_code,
        algorithm_version=algorithm_version,
        configuration_hash=config_hash,
        input_hash=input_hash,
        input_cutoff_at=cutoff,
        result_payload=payload,
        created_by=created_by,
        is_published=publish,
        published_at=timezone.now() if publish else None,
    )


def publish_calculation_run(run: CalculationRun) -> CalculationRun:
    """Mark ``run`` as the published result for its method, unpublishing
    any earlier published run for the same method. Historical runs are
    never deleted or rewritten."""
    with transaction.atomic():
        CalculationRun.objects.filter(
            period=run.period, method_code=run.method_code, is_published=True
        ).exclude(pk=run.pk).update(is_published=False, published_at=None)
        run.is_published = True
        run.published_at = timezone.now()
        run.save(update_fields=["is_published", "published_at", "updated_at"])
    return run


def current_two_round_qualifiers(period):
    """Live (non-persisting) two-round progress for the UI.

    Returns ``(qualifiers, first_round_winner, qualification_blocked)``
    derived from the stored first-round ballots without creating a
    ``CalculationRun``. ``qualifiers`` is the ordered tuple of qualifying
    candidate IDs (empty when undetermined); ``first_round_winner`` is the
    candidate who secured an absolute first-round majority, if any; and
    ``qualification_blocked`` flags an unresolvable qualification tie.
    """
    from apps.ballots.translation import translate as _translate
    from apps.counting.validation import normalise_configuration

    round_1 = _translate(period, TWO_ROUND, StageCode.ROUND_1)
    first_ballots = list(round_1.ballots)
    if not first_ballots:
        return (), None, False

    obj = MethodConfiguration.objects.filter(
        period=period, method_code=TWO_ROUND
    ).first()
    config = normalise_configuration(TWO_ROUND, obj.configuration if obj else {})
    result = two_round_count(
        first_ballots,
        None,
        candidates=list(round_1.candidates),
        qualifying_places=config.get("qualifying_places", 2),
    )
    return (
        result.second_round_candidates,
        result.first_round_winner,
        result.qualification_blocked,
    )
