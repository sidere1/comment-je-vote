"""Template filters/library helpers for the public site."""

from django import template
from django.urls import translate_url as _django_translate_url

register = template.Library()


@register.filter
def translate_url(path, lang_code):
    """Translate a language-prefixed URL path to ``lang_code``."""
    try:
        return _django_translate_url(path, lang_code)
    except Exception:
        # Non-resolvable path: fall back without a prefix change.
        return path
