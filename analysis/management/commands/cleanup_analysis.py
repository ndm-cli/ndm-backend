from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from analysis.models import Analysis


class Command(BaseCommand):
    """
    Cleanup analysis cache
    Flags:
    --dry-run: Show how many analyses would be deleted without deleting them.
    """

    help = "Deletes cached analyses that have not been accessed for 90 days."

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show how many analyses would be deleted without deleting them.",
        )

    def handle(self, *args, **options) -> None:
        cutoff = timezone.now() - timedelta(days=settings.ANALYSIS_CACHE_RETENTION_DAYS)

        queryset = Analysis.objects.filter(last_accessed__lt=cutoff) # get analyses that have not been accessed for X days
        count = queryset.count()

        if options["dry_run"]: # the dry-run flag
            self.stdout.write(
                self.style.WARNING(
                    f"Dry run: Would delete {count} analyses."
                )
            )
            return

        if count == 0: # If no expired analyses are found
            self.stdout.write(
                self.style.SUCCESS("No expired analyses found.")
            )
            return

        deleted_count, _ = queryset.delete() # delete the expired analyses

        self.stdout.write(
            self.style.SUCCESS(
                f"Deleted {deleted_count} analyses."
            )
        )