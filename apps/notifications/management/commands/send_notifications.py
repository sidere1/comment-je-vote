"""Send publication notifications for periods with published results.

Runs as a scheduler job (cron/systemd). For each pending notification
request whose period already has published results, an email is sent via the
configured Django email backend. Successful sends delete the record
immediately; failures retry up to ``NOTIFY_MAX_ATTEMPTS`` and are then
scheduled for purge after ``NOTIFY_DELETE_AFTER_DAYS``.

Examples
--------
    manage.py send_notifications            # send pending notifications
    manage.py send_notifications --dry-run  # print what would be sent
"""

from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.notifications.sending import send_pending_notifications


class Command(BaseCommand):
    help = "Send published-result e-mail notifications and purge expired ones."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show pending counts without sending any e-mail.",
        )

    def handle(self, *args, **opts):
        dry_run = opts.get("dry_run")
        if dry_run:
            self._dry_run()
            return

        outcome = send_pending_notifications()
        self.stdout.write(
            f"sent={outcome.sent} failed={outcome.failed} "
            f"deferred={outcome.deferred} purged={outcome.purged}"
        )
        if outcome.error:
            self.stderr.write(f"error: {outcome.error}")

    def _dry_run(self):
        from apps.notifications.models import NotificationRequest

        pending = NotificationRequest.objects.filter(delete_after__isnull=True).count()
        self.stdout.write(f"{pending} notification request(s) eligible to send.")
