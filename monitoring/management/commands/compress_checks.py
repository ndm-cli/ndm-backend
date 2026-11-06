from django.core.management.base import BaseCommand
from datetime import date as date_class

from monitoring.models import Monitor
from monitoring.services import compress_and_delete_day


class Command(BaseCommand):
    help = "Compress and than delete all monitor checks for a given date."

    def add_arguments(self, parser):
        parser.add_argument(
            "--date",
            type=str,
            help="The date for which to compress and delete the checks (format: YYYY-MM-DD)",
        )

    def handle(self, *args, **options):
        target_date = date_class.fromisoformat(options["date"])

        monitors = Monitor.objects.all()

        self.stdout.write(f"Checking {monitors.count()} monitor(s)...")

        for monitor in monitors:
            try:
                compress_and_delete_day(monitor, target_date)
            except Exception as exc:
                self.stdout.write(
                    self.style.ERROR(
                        f"✗ {monitor.name}: {exc}"
                    )
                )
                continue

            self.stdout.write(
                self.style.SUCCESS(
                    f"✓ {monitor.name}: Compressed and deleted checks for {target_date}"
                )
            )

        self.stdout.write(self.style.SUCCESS("Finished."))