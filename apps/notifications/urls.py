"""Public notification sign-up URLs (i18n-prefixed)."""

from django.urls import path

from .views import create_notification_request

app_name = "notifications"

urlpatterns = [
    path(
        "<slug:slug>/notify/",
        create_notification_request,
        name="create_notification_request",
    ),
]
