"""Response-security middleware (minimal, no external dependency).

Sets ``Content-Security-Policy`` and ``Permissions-Policy`` on responses.

The public site ships no scripts, but chart bars use inline ``style``
attributes for their widths, so ``style-src`` allows ``'unsafe-inline'``
(scoped to styles only; ``script-src`` stays strict). Django's admin requires
inline scripts/styles, so it receives its own permissive policy.
"""

from django.conf import settings
from django.utils.deprecation import MiddlewareMixin

# Public site: zero external requests; no inline scripts. Allow inline styles
# only because D2 renders bar widths via style attributes.
PUBLIC_CSP = [
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data:",
    "font-src 'self'",
    "connect-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "frame-ancestors 'none'",
    "form-action 'self'",
]

# Django admin: uses inline scripts/styles and a JSON-ready eval context.
ADMIN_CSP = [
    "default-src 'self'",
    "script-src 'self' 'unsafe-inline' 'unsafe-eval'",
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data:",
    "font-src 'self'",
    "connect-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "frame-ancestors 'self'",
    "form-action 'self'",
]

# Disable expensive/unused browser features on every response.
PERMISSIONS_POLICY = "camera=(), microphone=(), geolocation=(), payment=(), usb=()"


class SecurityHeadersMiddleware(MiddlewareMixin):
    """Attach CSP + Permissions-Policy headers to every response."""

    def process_response(self, request, response):
        response["Content-Security-Policy"] = "; ".join(PUBLIC_CSP)
        response["Permissions-Policy"] = PERMISSIONS_POLICY
        response["Cross-Origin-Resource-Policy"] = "same-origin"

        admin_path = getattr(settings, "ADMIN_URL_PREFIX", "/admin/")
        if request.path.startswith(admin_path):
            response["Content-Security-Policy"] = "; ".join(ADMIN_CSP)
        return response
