from django.contrib import admin

from .admin_export import (
    export_runs_csv,
    export_runs_json,
)
from .models import CalculationRun


@admin.register(CalculationRun)
class CalculationRunAdmin(admin.ModelAdmin):
    actions = (export_runs_csv, export_runs_json)
    list_display = (
        "period",
        "method_code",
        "algorithm_version",
        "is_published",
        "published_at",
        "input_cutoff_at",
        "created_at",
    )
    list_filter = ("period", "method_code", "is_published")
    readonly_fields = ("id", "created_at", "updated_at")
