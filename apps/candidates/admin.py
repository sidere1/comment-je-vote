from django.contrib import admin

from .models import Candidate, PeriodCandidate


@admin.register(Candidate)
class CandidateAdmin(admin.ModelAdmin):
    list_display = ("internal_reference", "created_at", "updated_at")
    search_fields = ("internal_reference",)
    ordering = ("internal_reference",)


@admin.register(PeriodCandidate)
class PeriodCandidateAdmin(admin.ModelAdmin):
    list_display = (
        "display_name",
        "surname_sort_key",
        "period",
        "status",
        "display_order",
    )
    list_filter = ("status", "period")
    search_fields = ("display_name", "surname_sort_key")
