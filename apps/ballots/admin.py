from django.contrib import admin

from apps.results.admin_export import (
    export_ballots_csv,
    export_ballots_json,
)
from .models import Ballot, BallotEntry


class BallotEntryInline(admin.TabularInline):
    model = BallotEntry
    extra = 0
    fields = ("period_candidate", "selected", "approved", "rank", "score", "grade_code")
    raw_id_fields = ("period_candidate",)


@admin.register(Ballot)
class BallotAdmin(admin.ModelAdmin):
    actions = (export_ballots_csv, export_ballots_json)
    list_display = (
        "id",
        "period",
        "participant",
        "method_code",
        "stage_code",
        "is_blank",
        "submitted_at",
    )
    list_filter = ("period", "method_code", "stage_code", "is_blank")
    readonly_fields = (
        "id",
        "submitted_at",
        "validation_version",
        "idempotency_key",
    )
    inlines = (BallotEntryInline,)
