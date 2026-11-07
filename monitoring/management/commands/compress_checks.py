from inspect import FullArgSpec

from django.core.management.base import BaseCommand, CommandError
from datetime import date as date_class
from datetime import timedelta

from monitoring.models import Monitor, MonitorCheck
from monitoring.services import compress_and_delete_day


class Command(BaseCommand):
    help = "Compress and than delete all monitor checks for a given date."

    def add_arguments(self, parser):
        parser.add_argument(
            "--date",
            type=str,
            help="The date for which to compress and delete the checks (format: YYYY-MM-DD)",
        )
        parser.add_argument(
            "--last-week",
            action="store_true",
            help="If set, compress and delete checks of the day 7 days ago from today.",
        )
        parser.add_argument(
            "--all",
            action="store_true",
            help="If set, compress and delete checks for all monitors.",
        )

    def handle(self, *args, **options):
        compress_all = options["all"]

        if compress_all and options["last_week"] or compress_all and options["date"] or options["last_week"] and options["date"]:
            raise CommandError("you can't have more than one flag")

        if options["last_week"]:
            target_date = date_class.today() - timedelta(days=7)
        elif not compress_all:
            if not options["date"]:
                raise CommandError("You must provide --date, --last-week or --all.")

            target_date = date_class.fromisoformat(options["date"])

        monitors = Monitor.objects.all()

        self.stdout.write(f"Checking {monitors.count()} monitor(s)...")

        for monitor in monitors:
            try:
                if compress_all:
                    dates = (
                        MonitorCheck.objects
                        .filter(monitor=monitor)
                        .dates("checked_at", "day")
                    )

                    for target_date in dates:
                        compress_and_delete_day(monitor, target_date)

                    self.stdout.write(
                        self.style.SUCCESS(
                            f"✓ {monitor.name}: Compressed and deleted all checks."
                        )
                    )

                else:
                    compress_and_delete_day(monitor, target_date)

                    self.stdout.write(
                        self.style.SUCCESS(
                            f"✓ {monitor.name}: Compressed and deleted checks for {target_date}."
                        )
                    )

            except Exception as exc:
                self.stdout.write(
                    self.style.ERROR(f"✗ {monitor.name}: {exc}")
                )

        self.stdout.write(self.style.SUCCESS("Finished."))