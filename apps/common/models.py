"""
Shared mixins for app models.

Provides a UUID primary key convention used across the project for
objects that benefit from non-sequential identifiers (participants,
ballots, periods), and standard timestamp fields.
"""

import uuid as uuid_lib

from django.db import models


class UUIDPrimaryKeyMixin(models.Model):
    """Gives a model a UUID primary key."""

    id = models.UUIDField(primary_key=True, default=uuid_lib.uuid4, editable=False)

    class Meta:
        abstract = True


class TimestampedMixin(models.Model):
    """Adds created_at / updated_at fields."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
