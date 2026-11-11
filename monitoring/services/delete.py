from datetime import datetime

from django.utils import timezone

from monitoring.models import Monitor, MonitorCheck


def delete_a_day_of_monitor_checks(monitor: Monitor, date) -> None:
    """
    Deletes a day's worth of monitor checks.
    :param monitor: The monitor for which to delete the checks.
    :param date: the date for which to delete the checks (should be a date object, not datetime)
    :return: None
    """
    start = timezone.make_aware(
        datetime.combine(date, datetime.min.time())
    )  # min time of the day aware to the timezone
    end = timezone.make_aware(datetime.combine(date, datetime.max.time()))  # max time of the day aware to the timezone

    # Delete all checks for the monitor on the specified date
    MonitorCheck.objects.filter(
        monitor=monitor,
        checked_at__gte=start,
        checked_at__lte=end,
    ).delete()
