"""Service for recording an anonymous demographic response."""

from __future__ import annotations

from .models import DemographicResponse


def record_response(payload: dict) -> DemographicResponse:
    """Persist one demographic response.

    ``payload`` must contain only the demographic attributes (age group,
    region code, gender). This function deliberately takes no participant,
    ballot, email or session reference — a response is stored completely
    unlinked, with no join path to any ballot or participant.
    """
    return DemographicResponse.objects.create(
        age_group=payload.get("age_group", ""),
        region_code=payload.get("region_code", ""),
        gender=payload.get("gender", ""),
    )
