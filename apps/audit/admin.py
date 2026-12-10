from django.contrib import admin

from .models import AdminAuditEvent


@admin.register(AdminAuditEvent)
class AdminAuditEventAdmin(admin.ModelAdmin):
    list_display = (
        "timestamp",
        "admin_user",
        "action",
        "object_type",
        "object_id",
        "outcome",
    )
    list_filter = ("action", "outcome", "timestamp")
    search_fields = ("action", "object_type", "object_id")
    # Audit records should not be editable through the admin.
    readonly_fields = (
        "id",
        "admin_user",
        "action",
        "object_type",
        "object_id",
        "timestamp",
        "outcome",
        "before_summary",
        "after_summary",
        "request_id",
    )

    def has_add_permission(self, request):  # noqa: D102
        return False

    def has_change_permission(self, request, obj=None):  # noqa: D102
        return False

    def has_delete_permission(self, request, obj=None):  # noqa: D102
        return False
