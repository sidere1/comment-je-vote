"""Recount voting periods and publish eligible results.

Used by the scheduler (cron/systemd) to keep published results current at a
bounded cadence, and by administrators for a targeted recount. Reuses the
latest ``CalculationRun`` when the input is unchanged (identical hashes), so
repeated runs do not grow history.

Examples
--------
    # Recount and publish every period.
    manage.py recount_periods

    # Recount only one period.
    manage.py recount_periods --period mon-periode

    # Report readiness for every method without writing anything.
    manage.py recount_periods --dry-run
"""

from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError

from apps.periods.models import VotingPeriod
from apps.results.publication import (
    enabled_method_codes,
    method_is_ready_for_publication,
    valid_ballot_count,
)
from apps.results.services import refresh_period


class Command(BaseCommand):
    help = "Recount enabled methods for voting periods and publish eligible results."

    def add_arguments(self, parser):
        parser.add_argument(
            "--period",
            dest="slug",
            default=None,
            help="Only recount the period with this slug (default: all periods).",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report readiness for each method without writing any run.",
        )

    def handle(self, *args, **opts):
        slug = opts.get("slug")
        dry_run = opts.get("dry_run")

        if slug is not None:
            periods = [get_object_or_404_slug(slug)]
        else:
            periods = list(VotingPeriod.objects.order_by("starts_at", "slug"))

        if not periods:
            raise CommandError("No voting periods found.")

        for period in periods:
            if dry_run:
                self._dry_run(period)
            else:
                self._refresh(period)

    def _dry_run(self, period):
        self.stdout.write(f"[dry-run] {period.slug}")
        for code in enabled_method_codes(period):
            valid = valid_ballot_count(period, code)
            ready = method_is_ready_for_publication(period, code)
            self.stdout.write(
                f"    {code:<20} valid={valid:<3} ready={'YES' if ready else 'no'}"
            )

    def _refresh(self, period):
        runs = refresh_period(period, publish=True)
        published = [r for r in runs if r.is_published]
        self.stdout.write(
            f"{period.slug}: {len(runs)} method(s) recounted, "
            f"{len(published)} published."
        )


def get_object_or_404_slug(slug):
    from django.shortcuts import get_object_or_404

    return get_object_or_404(VotingPeriod, slug=slug)
