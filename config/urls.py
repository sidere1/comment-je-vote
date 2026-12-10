"""Root URL configuration."""

from django.conf import settings
from django.conf.urls.i18n import i18n_patterns
from django.contrib import admin
from django.urls import include, path

from apps.periods.views import SitemapView, robots_txt

urlpatterns = [
    path("admin/", admin.site.urls),
    path("robots.txt", robots_txt),
    path("sitemap.xml", SitemapView.as_view()),
]

# Public site URLs are wrapped in i18n_patterns so they are served under
# /en/... and /fr/...
urlpatterns += i18n_patterns(
    path("", include("apps.periods.urls", namespace="periods")),
    path("", include("apps.candidates.urls", namespace="candidates")),
    path("", include("apps.notifications.urls", namespace="notifications")),
    path("", include("apps.demographics.urls", namespace="demographics")),
)

if settings.DEBUG:
    from django.conf.urls.static import static

    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
