from datetime import timedelta
from django.utils import timezone
from monitoring.models import Monitor, MonitorCheck, MonitorStorageCompressed


def get_status(checks_total: int, checks_up: int) -> str:
    """
    Determines the status of a monitor based on the number of checks and successful checks.
    """
    if checks_total == 0:
        return "no_data"

    if checks_up == checks_total:
        return "up"

    failed = checks_total - checks_up
    percentage = checks_up / checks_total * 100

    # Ein einzelner Fehler soll nur Degraded auslösen.
    if failed == 1 or percentage >= 90:
        return "degraded"

    if percentage >= 50:
        return "partial_outage"

    return "major_outage"

def build_uptime_response(monitor: Monitor, days: int = 90):
    """
    Builds a response containing uptime information for a given monitor over a specified number of days and the current status of the monitor.
    :param monitor:
    :param days:
    :return:
    """
    now = timezone.now()
    start = now - timedelta(days=days)

    checks = MonitorCheck.objects.filter(
        monitor=monitor,
        checked_at__gte=start,
    ).order_by("checked_at")

    checks_compressed = MonitorStorageCompressed.objects.filter(
        monitor=monitor,
        checked_at__gte=start,
    ).order_by("checked_at")

    print(f"Found {checks.count()} checks and {checks_compressed.count()} compressed checks for monitor {monitor.id} in the last {days} days.")

    latest_check = checks.last()

    recent_checks = list(
        checks.order_by("-checked_at")[:12]
    )

    recent_total = len(recent_checks)
    recent_up = sum(check.is_up for check in recent_checks)

    current_status = get_status(recent_total, recent_up)

    daily_uncompressed = {}
    for check in checks:
        date = check.checked_at.date()

        if date not in daily_uncompressed:
            daily_uncompressed[date] = {
                "checks_total": 0,
                "checks_up": 0,
            }

        daily_uncompressed[date]["checks_total"] += 1

        if check.is_up:
            daily_uncompressed[date]["checks_up"] += 1

        print(f"Uncompressed data for {check.checked_at}: {daily_uncompressed[check.checked_at.date()]}")


    daily = {}

    for check in checks_compressed:
        daily[check.checked_at.date()] = {
            "status": get_status(check.total_count, check.up_count),
            "percentage": check.uptime_percentage,
            "checks_total": check.total_count,
            "checks_up": check.up_count,
        }
        print(f"Compressed data for {check.checked_at}: {daily[check.checked_at.date()]}")

    days_data = []
    for offset in range(days - 1, -1, -1):
        date = (now - timedelta(days=offset)).date()
        data_uncompressed = daily_uncompressed.get(date)

        if data_uncompressed is not None:
            percentage = (
                    data_uncompressed["checks_up"] / data_uncompressed["checks_total"] * 100
            )
            days_data.append({
                "date": date,
                "status": get_status(
                    data_uncompressed["checks_total"],
                    data_uncompressed["checks_up"],
                ),
                "percentage": round(percentage, 2),
                "checks_total": data_uncompressed["checks_total"],
                "checks_up": data_uncompressed["checks_up"],
            })
            continue

        data = daily.get(date)

        if data is None:
            days_data.append({
                "date": date,
                "status": "no_data",
                "percentage": None,
                "checks_total": 0,
                "checks_up": 0,
            })
            continue
        print("Data for date:", date, data)

        days_data.append({
            "date": date,
            "status": data["status"],
            "percentage": data["percentage"],
            "checks_total": data["checks_total"],
            "checks_up": data["checks_up"],
        })

    total_checks = sum(day["checks_total"] for day in days_data)
    total_up = sum(day["checks_up"] for day in days_data)

    uptime_percentage = (
        total_up / total_checks * 100
        if total_checks
        else None
    )

    return {
        "monitor": {
            "id": monitor.id,
            "name": monitor.name,
            "check_type": monitor.check_type,
            "url": monitor.url,
        },
        "current": (
            {
                "is_up": latest_check.is_up,
                "status": current_status,
                "response_time_ms": latest_check.response_time_ms,
                "status_code": latest_check.status_code,
                "checked_at": latest_check.checked_at,
            }
            if latest_check
            else None
        ),
        "uptime": {
            "period_days": days,
            "percentage": (
                round(uptime_percentage, 2)
                if uptime_percentage is not None
                else None
            ),
            "days": days_data,
        },
    }