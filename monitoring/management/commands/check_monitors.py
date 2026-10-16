from django.core.management.base import BaseCommand

from monitoring.models import Monitor
from monitoring.services import check_monitor_master


class Command(BaseCommand):
    help = "Checks all enabled monitors."

    def handle(self, *args, **options):
        monitors = Monitor.objects.filter(enabled=True)

        self.stdout.write(f"Checking {monitors.count()} monitor(s)...")

        for monitor in monitors:
            try:
                check = check_monitor_master(monitor)
            except Exception as exc:
                self.stdout.write(
                    self.style.ERROR(
                        f"✗ {monitor.name}: {exc}"
                    )
                )
                continue

            if check.is_up:
                self.stdout.write(
                    self.style.SUCCESS(
                        f"✓ {monitor.name}: "
                        f"{check.status_code} "
                        f"({check.response_time_ms} ms)"
                    )
                )
            else:
                error = f" - {check.error}" if check.error else ""

                self.stdout.write(
                    self.style.ERROR(
                        f"✗ {monitor.name}: "
                        f"{check.status_code or 'ERROR'}"
                        f"{error}"
                    )
                )

        self.stdout.write(self.style.SUCCESS("Finished."))