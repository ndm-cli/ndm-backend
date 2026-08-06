from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone
from django.conf import settings

from analysis.models import Analysis


class Command(BaseCommand):
    help = "Deletes cached analyses that have not been accessed for 90 days."

    def handle(self, *args, **options):
        cutoff = timezone.now() - timedelta(days=settings.ANALYSIS_CACHE_RETENTION_DAYS)

        deleted_count, _ = Analysis.objects.filter(
            last_accessed__lt=cutoff,
        ).delete()

        self.stdout.write(
            self.style.SUCCESS(
                f"Deleted {deleted_count} cached analyses."
            )
        )