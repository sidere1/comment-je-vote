from django.contrib import admin

from .models import VotingPeriod


@admin.register(VotingPeriod)
class VotingPeriodAdmin(admin.ModelAdmin):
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
