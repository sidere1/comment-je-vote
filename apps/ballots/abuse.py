"""Abuse controls for ballot submission (Phase C4).

- ``django-ratelimit`` on the ballot-submission POST, keyed on the
  session-bound participant (never IP), so several people sharing one
  device are not penalised.
- A hidden ``honeypot`` field in the ballot forms: a filled honeypot means
  an automated client, whose submission is dropped silently (no ballot, no
  recount, no result mutation).
- Lightweight cache-backed monitoring counters (no PII) surfaced in the
  admin changelist.
"""

from __future__ import annotations

from django.core.cache import cache
from django.utils.translation import gettext_lazy as _

from django_ratelimit.core import is_ratelimited

from apps.participants.services import current_participant
from apps.periods.models import VotingPeriod

# Name of the hidden honeypot field present on every ballot form.
HONEYPOT_FIELD = "company_homepage"

# Cache TTL (seconds) for the monitoring counters below. Counters are cheap
# and rolling; a window that expires simply resets them.
COUNTER_TTL = 60 * 60


def _period_for_path(path: str) -> VotingPeriod | None:
    """Best-effort period lookup from an i18n URL like ``/fr/<slug>/``.

    Used only to derive a session-bound rate-limit key; returns None if the
    slug cannot be resolved so the caller can fall back gracefully.
    """
    parts = [p for p in path.split("/") if p]
    if len(parts) < 2:
        return None
    try:
        return VotingPeriod.objects.get(slug=parts[1])
    except VotingPeriod.DoesNotExist:
        return None


def ballot_rate(group, request) -> str:
    """Per-request rate (so tests/settings can tune it at runtime)."""
    from django.conf import settings

    return getattr(settings, "BALLOT_RATELIMIT_RATE", "20/m")


def participant_key(group, request) -> str:
    """Rate-limit key bound to the session participant — never the IP.

    Falls back to the Django session id when no participant is bound yet
    (i.e. on a session's first ballot, which creates its participant).
    """
    period = _period_for_path(request.path)
    if period is not None:
        participant = current_participant(period, request)
        if participant is not None:
            return f"participant:{participant.pk}"
    sid = request.session.session_key or getattr(
        request.session, "_session_key", ""
    )
    return f"session:{sid or 'anon'}"


def honeypot_filled(post_data) -> bool:
    """True if the hidden honeypot field was left non-empty (bot)."""
    value = post_data.get(HONEYPOT_FIELD, "")
    return bool(value and value.strip())


def is_ballot_limited(request, period) -> bool:
    """Apply the per-period, participant-keyed ballot rate limit.

    Increments the window counter on each POST and returns True once the
    limit is exceeded. Keyed on the session-bound participant (never the
    IP), so several people sharing one device are not penalised as one.
    """
    return is_ratelimited(
        request,
        group=f"ballot:{period.pk}",
        key=participant_key,
        rate=ballot_rate,
        method="POST",
        increment=True,
    )


# --- Monitoring counters (cache-backed, no PII) ---------------------------


def _counter_key(period, name: str) -> str:
    return f"cjv:abuse:{period.pk}:{name}"


def bump_counter(period, name: str) -> None:
    """Increment a period-scoped, PII-free monitoring counter."""
    key = _counter_key(period, name)
    try:
        cache.incr(key)
    except ValueError:  # key does not exist yet -> seed it
        cache.set(key, 1, COUNTER_TTL)


def read_counter(period, name: str) -> int:
    """Current value of a period-scoped monitoring counter (0 if never set)."""
    return int(cache.get(_counter_key(period, name), 0))


# Handy named counter keys surfaced in the admin changelist.
COUNTER_HONEYPOT = "honeypot"
COUNTER_RATE_LIMITED = "rate_limited"

_RATE_LIMITED_MSG = _(
    "Trop de tentatives de vote sur cet appareil pour le moment. "
    "Veuillez patienter quelques instants puis réessayer."
)
