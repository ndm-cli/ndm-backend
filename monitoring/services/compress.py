from datetime import datetime

from django.db.models import Count, Q
from django.utils import timezone

from monitoring.models import Monitor, MonitorCheck, MonitorStorageCompressed


def compress_a_day_of_monitor_checks(monitor: Monitor, date) -> MonitorStorageCompressed:
    """
    Compresses a day's worth of monitor checks into a single compressed record.
    :param monitor: The monitor for which to compress the checks.
    :param date: the date for which to compress the checks (should be a date object, not datetime)
    :return: The compressed record.
    """
    existing = MonitorStorageCompressed.objects.filter(
        monitor=monitor,
        checked_at=date,
    ).first()

    if existing:
        return existing

    start = timezone.make_aware(datetime.combine(date, datetime.min.time())) # min time of the day aware to the timezone
    end = timezone.make_aware(datetime.combine(date, datetime.max.time())) # max time of the day aware to the timezone

    checks = MonitorCheck.objects.filter( # get all checks for the monitor on the specified date
        monitor=monitor,
        checked_at__gte=start,
        checked_at__lte=end,
    )

    if not checks.exists():
        raise ValueError(
            f"No checks found for monitor {monitor.id} on {date}"
        )

    stats = checks.aggregate(
        total=Count("id"),
        up=Count("id", filter=Q(is_up=True)),
    )

    total_checks = stats["total"]
    up_checks = stats["up"]
    down_checks = total_checks - up_checks
    uptime_percentage = round((up_checks / total_checks) * 100, 2)

    compressed_record = MonitorStorageCompressed.objects.create(
        monitor=monitor,
        checked_at=date,
        total_count=total_checks,
        up_count=up_checks,
        down_count=down_checks,
        uptime_percentage=uptime_percentage,
    )

    return compressed_record