from django.contrib import admin
from django.utils.translation import gettext as _

from apps.candidates.models import PeriodCandidate
from apps.counting.models import MethodConfiguration
from apps.results.services import refresh_period

from .models import VotingPeriod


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
        self.message_user(
            request,
            _("Relance du d\u00e9compte pour %(count)d p\u00e9riode(s).")
            % {"count": queryset.count()},
        )
