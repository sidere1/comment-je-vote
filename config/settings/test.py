"""Test settings.

Reuse the dev settings but point at the local test database explicitly,
so the suite runs without a shell-exported password.
"""

import os

from .dev import *  # noqa: F401,F403
from .dev import DATABASES

os.environ.setdefault("DATABASE_PASSWORD", "comment_je_vote")

DATABASES["default"].update(
    {
        "NAME": "comment_je_vote_test",
        "USER": "comment_je_vote",
        "PASSWORD": "comment_je_vote",
        "HOST": "127.0.0.1",
        "PORT": "5432",
    }
)
