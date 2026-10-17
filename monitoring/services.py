import time

import redis
import requests
from datetime import timedelta
from django.utils import timezone
from django.conf import settings
from monitoring.models import Monitor, MonitorCheck

def check_monitor_master(monitor: Monitor) -> MonitorCheck:
    """
    Checks the status of a monitor based on its check type.
    """
    check_type = monitor.check_type

    if check_type == Monitor.CheckType.HTTP:
        return check_monitor_http(monitor)
    elif check_type == Monitor.CheckType.REDIS:
        # Implement Redis check logic here
        return check_monitor_redis(monitor)
    elif check_type == Monitor.CheckType.TCP:
        # Implement TCP check logic here
        raise NotImplementedError("TCP check is not implemented yet.")
    else:
        raise ValueError(f"Unsupported check type: {check_type}")


def check_monitor_http(monitor: Monitor) -> MonitorCheck:
    """
    Performs one health check for a monitor and stores the result.
    For HTTP monitors, it sends a GET request to the monitor's URL and checks if the response status code matches the expected status code.
    """

    start = time.monotonic()

    try:
        response = requests.get(
            monitor.url,
            timeout=monitor.timeout,
        )

        response_time_ms = round((time.monotonic() - start) * 1000)

        is_up = response.status_code == monitor.expected_status_code

        return MonitorCheck.objects.create(
            monitor=monitor,
            is_up=is_up,
            response_time_ms=response_time_ms,
            status_code=response.status_code,
        )

    except requests.RequestException as exc:
        return MonitorCheck.objects.create(
            monitor=monitor,
            is_up=False,
            response_time_ms=None,
            status_code=None,
            error=str(exc),
        )

def check_monitor_redis(monitor: Monitor) -> MonitorCheck:
    """Check a Redis monitor and store the result."""

    start = time.monotonic()

    client = redis.Redis.from_url(
        monitor.url,
        password=settings.REDIS_PASSWORD,
        socket_connect_timeout=monitor.timeout,
        socket_timeout=monitor.timeout,
    )

    try:
        response = client.ping()
        response_time_ms = round((time.monotonic() - start) * 1000)

        return MonitorCheck.objects.create(
            monitor=monitor,
            is_up=response is True,
            response_time_ms=response_time_ms,
            status_code=None,
        )

    except redis.exceptions.RedisError as exc:
        return MonitorCheck.objects.create(
            monitor=monitor,
            is_up=False,
            response_time_ms=None,
            status_code=None,
            error=str(exc),
        )

    finally:
        client.close()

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

    latest_check = checks.last()

    recent_checks = list(
        checks.order_by("-checked_at")[:12]
    )

    recent_total = len(recent_checks)
    recent_up = sum(check.is_up for check in recent_checks)

    current_status = get_status(recent_total, recent_up)

    daily = {}

    for check in checks:
        date = check.checked_at.date()

        if date not in daily:
            daily[date] = {
                "checks_total": 0,
                "checks_up": 0,
            }

        daily[date]["checks_total"] += 1

        if check.is_up:
            daily[date]["checks_up"] += 1

    days_data = []

    for offset in range(days - 1, -1, -1):
        date = (now - timedelta(days=offset)).date()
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

        percentage = (
                data["checks_up"] / data["checks_total"] * 100
        )

        days_data.append({
            "date": date,
            "status": get_status(
                data["checks_total"],
                data["checks_up"],
            ),
            "percentage": round(percentage, 2),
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