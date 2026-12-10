"""AES-256-GCM encryption for notification emails.

The stored email is encrypted at rest with AES-256-GCM via the
``cryptography`` package. The key comes from ``settings.NOTIFICATION_ENCRYPTION_KEY``
(a 32-byte, URL-safe/base64 value) when set, otherwise it is deterministically
derived from ``settings.SECRET_KEY``. Each blob stores a fresh random nonce
prepended to the ciphertext, so the same email encrypts to a different blob
every time.

The stored record deliberately holds no participant, ballot or session id:
the only data kept is the encrypted email and the owning period.
"""

from __future__ import annotations

import base64
import hashlib
import os

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_NONCE_BYTES = 12
_DERIVATION_SALT = b":cjv-notify-v1"


def _key_bytes() -> bytes:
    raw = getattr(settings, "NOTIFICATION_ENCRYPTION_KEY", "")
    if raw:
        try:
            key = base64.b64decode(raw)
        except (ValueError, TypeError) as exc:
            raise ImproperlyConfigured(
                "NOTIFICATION_ENCRYPTION_KEY must be a base64-encoded 32-byte key."
            ) from exc
        if len(key) != 32:
            raise ImproperlyConfigured(
                "NOTIFICATION_ENCRYPTION_KEY must decode to exactly 32 bytes."
            )
        return key
    # Deterministic derivation from the project secret key (dev/test default).
    return hashlib.sha256(settings.SECRET_KEY.encode() + _DERIVATION_SALT).digest()


def encrypt(plaintext: str) -> bytes:
    """Encrypt ``plaintext`` and return ``nonce || ciphertext``."""
    if not isinstance(plaintext, str):
        raise TypeError("plaintext must be a str")
    nonce = os.urandom(_NONCE_BYTES)
    ciphertext = AESGCM(_key_bytes()).encrypt(nonce, plaintext.encode("utf-8"), None)
    return nonce + ciphertext


def decrypt(blob: bytes) -> str:
    """Decrypt a blob produced by :func:`encrypt`."""
    if len(blob) < _NONCE_BYTES:
        raise ValueError("invalid encrypted blob")
    nonce = blob[:_NONCE_BYTES]
    ciphertext = blob[_NONCE_BYTES:]
    return AESGCM(_key_bytes()).decrypt(nonce, ciphertext, None).decode("utf-8")
