import time

import requests

from monitoring.models import Monitor, MonitorCheck


def check_monitor(monitor: Monitor) -> MonitorCheck:
    """
    Performs one health check for a monitor and stores the result.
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