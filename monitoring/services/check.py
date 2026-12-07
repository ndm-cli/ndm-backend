import time

import redis
import requests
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
        response = requests.get(  # TODO: Consider adding SSRF security mechanisms. (Validate the URLs)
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
