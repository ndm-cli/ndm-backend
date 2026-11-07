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
        parser.add_argument(
            "--older-than",
            type=int,
            help="If set, compress and delete checks older than the specified number of days.",
        )

    def handle(self, *args, **options):
        compress_all = options["all"]
        last_week = options["last_week"]
        older_than = options["older_than"]
        target_date = None

        # Validate arguments
        selected_options = [
            options["date"] is not None,
            last_week,
            compress_all,
            older_than is not None,
        ]

        if sum(selected_options) != 1:
            raise CommandError(
                "You must provide exactly one of: --date, --last-week, --all or --older-than."
            )

        if older_than is not None and older_than < 0:
            raise CommandError("--older-than must be greater than or equal to 0.")

        if last_week:
            target_date = date_class.today() - timedelta(days=7)

        elif options["date"]:
            try:
                target_date = date_class.fromisoformat(options["date"])
            except ValueError:
                raise CommandError("Invalid date format. Use YYYY-MM-DD.")

        elif older_than is not None:
            cutoff_date = date_class.today() - timedelta(days=older_than)

        monitors = Monitor.objects.all()

        self.stdout.write(f"Checking {monitors.count()} monitor(s)...")

        for monitor in monitors:
            try:
                if compress_all or older_than is not None:
                    dates = (
                        MonitorCheck.objects
                        .filter(monitor=monitor)
                        .dates("checked_at", "day")
                    )

                    if older_than is not None:
                        dates = [
                            check_date
                            for check_date in dates
                            if check_date < cutoff_date
                        ]

                    for target_date in dates:
                        compress_and_delete_day(monitor, target_date)

                    message = (
                        "all checks"
                        if compress_all
                        else f"checks older than {older_than} days"
                    )

                    self.stdout.write(
                        self.style.SUCCESS(
                            f"✓ {monitor.name}: Compressed and deleted {message}."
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