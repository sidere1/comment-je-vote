from django.contrib import admin

from .models import Participant


@admin.register(Participant)
class ParticipantAdmin(admin.ModelAdmin):
    list_display = ("id", "period", "created_at", "last_activity_at")
    list_filter = ("period", "created_at")
