from django.contrib import admin

from .models import DemographicResponse


@admin.register(DemographicResponse)
class DemographicResponseAdmin(admin.ModelAdmin):
    list_display = ("id", "age_group", "region_code", "gender", "submitted_at")
    list_filter = ("age_group", "region_code", "gender")
