from django.contrib import admin

from .models import NotificationRequest


@admin.register(NotificationRequest)
class NotificationRequestAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "period",
        "status",
        "attempt_count",
        "last_attempt_at",
        "sent_at",
        "delete_after",
    )
    list_filter = ("period", "status")
    # Do not expose the encrypted email or identifier fields here.
    readonly_fields = ("id", "created_at", "updated_at")
