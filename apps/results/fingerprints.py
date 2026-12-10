"""Canonical JSON fingerprinting for reproducible calculation runs.

A ``CalculationRun`` stores two SHA-256 fingerprints so the result can be
reproduced from recorded inputs alone:

- ``input_hash``      over the exact canonical counting inputs
                       (candidate universe + per-method ballots + stats),
- ``configuration_hash`` over the validated method configuration plus the
                       algorithm version that produced the run.

Serialisation is deterministic: dict keys are sorted, tuples become lists,
UUIDs become strings, and JSON separators are pinned. Two runs that share
``input_hash`` + ``configuration_hash`` + ``algorithm_version`` are
guaranteed to recompute to an identical ``result_payload`` under the same
version of the counting engine.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from typing import Any, Dict

_FINGERPRINT_SEP = "|"


def _normalise(obj: Any) -> Any:
    """Recursively convert ``obj`` into a JSON-safe, deterministic form."""
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, uuid.UUID):
        return str(obj)
    if isinstance(obj, dict):
        out: Dict[str, Any] = {}
        for key, value in obj.items():
            out[_key_text(key)] = _normalise(value)
        return out
    if isinstance(obj, (list, tuple)):
        return [_normalise(item) for item in obj]
    # Fallback: anything unexpected is stringified so hashing never crashes.
    return str(obj)


def _key_text(key: Any) -> str:
    if isinstance(key, str):
        return key
    if isinstance(key, (int, float, bool)) or key is None:
        return _FINGERPRINT_SEP.join([type(key).__name__, str(key)])
    return _FINGERPRINT_SEP.join(str(part) for part in key)


def canonical_bytes(obj: Any) -> bytes:
    """Serialize ``obj`` to deterministic JSON bytes."""
    return json.dumps(
        _normalise(obj),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")


def sha256_text(*parts: Any) -> str:
    """Combine multiple objects into one SHA-256 hex fingerprint."""
    digest = hashlib.sha256()
    for part in parts:
        body = canonical_bytes(part)
        digest.update(str(len(body)).encode("ascii"))
        digest.update(b":")
        digest.update(body)
        digest.update(b"\x00")
    return digest.hexdigest()


def input_fingerprint(method_code: str, stage_code: str, ballots: list, candidates: list, stats: dict) -> str:
    """Fingerprint of the exact counting inputs for one stage."""
    return sha256_text(
        {
            "method_code": method_code,
            "stage_code": stage_code,
            "ballots": ballots,
            "candidates": candidates,
            "stats": stats,
        }
    )


def configuration_fingerprint(method_code: str, configuration: dict, algorithm_version: str) -> str:
    """Fingerprint of the validated method configuration and version."""
    return sha256_text(
        {
            "method_code": method_code,
            "configuration": _normalise(configuration),
            "algorithm_version": algorithm_version,
        }
    )
