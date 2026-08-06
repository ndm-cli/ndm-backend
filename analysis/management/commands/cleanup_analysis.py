from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone
from django.conf import settings

from analysis.models import Analysis


class Command(BaseCommand):
    help = "Deletes cached analyses that have not been accessed for 90 days."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show how many analyses would be deleted without deleting them.",
        )

    def handle(self, *args, **options):
        cutoff = timezone.now() - timedelta(days=settings.ANALYSIS_CACHE_RETENTION_DAYS)

        queryset = Analysis.objects.filter(last_accessed__lt=cutoff)
        count = queryset.count()
        if options["dry_run"]:
            self.stdout.write(
                self.style.WARNING(
                    f"Dry run: Would delete {count} analyses."
                )
            )
            return

        if count == 0:
            self.stdout.write(
                self.style.SUCCESS("No expired analyses found.")
            )
            return

        deleted_count, _ = queryset.delete()

        self.stdout.write(
            self.style.SUCCESS(
                f"Deleted {deleted_count} analyses."
            )
        )