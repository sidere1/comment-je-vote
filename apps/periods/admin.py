from django.contrib import admin
from django.utils.translation import gettext as _

from apps.audit.services import record, summarise
from apps.ballots.abuse import (
    COUNTER_HONEYPOT,
    COUNTER_RATE_LIMITED,
    read_counter,
)
from apps.candidates.models import PeriodCandidate
from apps.counting.models import MethodConfiguration
from apps.results.services import refresh_period

from .models import VotingPeriod


def _period_summary(period) -> dict:
    """Secret-free composite summary of a period plus its period-scoped
    candidate snapshots and method configurations."""
    return {
        "period": summarise(period),
        "candidates": [summarise(pc) for pc in period.candidates.all()],
        "method_configurations": [
            summarise(mc) for mc in period.method_configurations.all()
        ],
    }


class PeriodCandidateInline(admin.TabularInline):
    """Per-period candidate-list version: the immutable snapshot for the
    period. Candidate-list changes belong to this period and never mutate
    past runs."""

    model = PeriodCandidate
    extra = 0
    raw_id_fields = ("candidate",)
    fields = (
        "candidate",
        "display_name",
        "surname_sort_key",
        "status",
        "display_order",
        "biography",
        "source_url",
    )


class MethodConfigurationInline(admin.TabularInline):
    """Per-method configuration within one period: enable/disable, score
    scales, MJ grade levels, opens/closes and the algorithm version."""

    model = MethodConfiguration
    extra = 0
    fields = ("method_code", "enabled", "configuration", "algorithm_version")


@admin.register(VotingPeriod)
class VotingPeriodAdmin(admin.ModelAdmin):
    inlines = (PeriodCandidateInline, MethodConfigurationInline)

    list_display = (
        "title",
        "slug",
        "status",
        "starts_at",
        "ends_at",
        "first_round_threshold",
        "alternative_publication_threshold",
        "published_at",
        "honeypot_count",
        "rate_limited_count",
        "created_at",
    )
    list_filter = ("status", "created_at")
    search_fields = ("title", "slug")
    readonly_fields = ("created_at", "updated_at")
    actions = (
        "mark_scheduled",
        "mark_open",
        "mark_closed",
        "mark_archived",
        "run_recount_now",
    )

    def honeypot_count(self, obj):
        return read_counter(obj, COUNTER_HONEYPOT)

    honeypot_count.short_description = _("Honeypots détectés")
    honeypot_count.admin_order_field = None

    def rate_limited_count(self, obj):
        return read_counter(obj, COUNTER_RATE_LIMITED)

    rate_limited_count.short_description = _("Tentatives limitées")
    rate_limited_count.admin_order_field = None

    def save_model(self, request, obj, form, change):
        # Capture the pre-save state (old period fields and old inlines) so
        # ``save_related`` can record an accurate before/after pair.
        before = None
        if change:
            try:
                before = _period_summary(type(obj).objects.get(pk=obj.pk))
            except type(obj).DoesNotExist:
                before = None
        super().save_model(request, obj, form, change)
        obj._audit_before = before

    def save_related(self, request, form, formsets, change):
        """Audit a create/update covering the period *and* its candidate
        snapshots and method configurations (saved by ``super()``)."""
        super().save_related(request, form, formsets, change)
        period = form.instance
        record(
            "create" if not change else "update",
            request,
            object_type="voting_period",
            object_id=period.pk,
            before=getattr(period, "_audit_before", None),
            after=_period_summary(period),
        )

    def delete_model(self, request, obj):
        before = _period_summary(obj)
        record(
            "delete",
            request,
            object_type="voting_period",
            object_id=obj.pk,
            before=before,
        )
        super().delete_model(request, obj)

    # -- group action helpers --------------------------------------------
    @admin.action(description=_("Passer en programme"))
    def mark_scheduled(self, request, queryset):
        updated = queryset.update(status=VotingPeriod.Status.SCHEDULED)
        self.message_user(
            request,
            _("%(count)d p\u00e9riode(s) pass\u00e9e(s) en « programm\u00e9e ».")
            % {"count": updated},
        )

    @admin.action(description=_("Ouvrir le vote"))
    def mark_open(self, request, queryset):
        updated = queryset.update(status=VotingPeriod.Status.OPEN)
        self.message_user(
            request,
            _("%(count)d p\u00e9riode(s) ouverte(s) au vote.") % {"count": updated},
        )

    @admin.action(description=_("Fermer les votes"))
    def mark_closed(self, request, queryset):
        updated = queryset.update(status=VotingPeriod.Status.CLOSED)
        self.message_user(
            request,
            _("%(count)d p\u00e9riode(s) ferm\u00e9e(s) au vote.") % {"count": updated},
        )

    @admin.action(description=_("Archiver"))
    def mark_archived(self, request, queryset):
        updated = queryset.update(status=VotingPeriod.Status.ARCHIVED)
        self.message_user(
            request,
            _("%(count)d p\u00e9riode(s) archiv\u00e9e(s).") % {"count": updated},
        )

    @admin.action(description=_("Relancer le d\u00e9compte maintenant"))
    def run_recount_now(self, request, queryset):
        """Recount every enabled method and publish results meeting their
        publication threshold; unchanged inputs reuse the latest run."""
        for period in queryset:
            refresh_period(period, publish=True)
            record(
                "recount",
                request,
                object_type="voting_period",
                object_id=period.pk,
                after=_period_summary(period),
            )
        self.message_user(
            request,
            _("Relance du d\u00e9compte pour %(count)d p\u00e9riode(s).")
            % {"count": queryset.count()},
        )
