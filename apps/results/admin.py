from django.contrib import admin

from .models import CalculationRun


@admin.register(CalculationRun)
class CalculationRunAdmin(admin.ModelAdmin):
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
