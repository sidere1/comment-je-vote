from django.contrib import admin

from .models import MethodConfiguration


@admin.register(MethodConfiguration)
class MethodConfigurationAdmin(admin.ModelAdmin):
    list_display = (
        "period",
        "method_code",
        "enabled",
        "opens_at",
        "closes_at",
        "algorithm_version",
    )
    list_filter = ("period", "method_code", "enabled")
