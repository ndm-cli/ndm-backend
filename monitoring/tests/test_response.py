
from datetime import datetime, time, timedelta
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from monitoring.models import Monitor, MonitorCheck, MonitorStorageCompressed
from monitoring.services.response import (
    get_status,
    build_uptime_response,
)


class GetStatusTests(SimpleTestCase):

    def test_no_data(self):
        self.assertEqual(get_status(0, 0), "no_data")

    def test_all_checks_successful(self):
        self.assertEqual(get_status(10, 10), "up")

    def test_single_failed_check(self):
        self.assertEqual(get_status(10, 9), "degraded")

    def test_exactly_90_percent(self):
        self.assertEqual(get_status(10, 9), "degraded")

    def test_at_least_50_percent(self):
        self.assertEqual(get_status(10, 5), "partial_outage")

    def test_below_50_percent(self):
        self.assertEqual(get_status(10, 4), "major_outage")

    def test_major_outage_with_no_successful_checks(self):
        self.assertEqual(get_status(10, 0), "major_outage")


class BuildUptimeResponseTests(TestCase):

    def setUp(self):
        self.now = timezone.now()

        # Freeze the current time for reproducible results.
        self.time_patcher = patch(
            "monitoring.services.response.timezone.now",
            return_value=self.now,
        )
        self.time_patcher.start()
        self.addCleanup(self.time_patcher.stop)

        self.monitor = Monitor.objects.create(
            name="Test HTTP",
            check_type=Monitor.CheckType.HTTP,
            url="https://example.com",
            expected_status_code=200,
            timeout=5,
        )

        self.other_monitor = Monitor.objects.create(
            name="Other HTTP",
            check_type=Monitor.CheckType.HTTP,
            url="https://example.org",
            expected_status_code=200,
            timeout=5,
        )

    def create_check(self, monitor, day, is_up=True, hour=12, minute=0):
        """
        Creates a MonitorCheck with a specific timestamp.
        """
        checked_at = timezone.make_aware(
            datetime.combine(day, time(hour=hour, minute=minute))
        )

        check = MonitorCheck.objects.create(
            monitor=monitor,
            is_up=is_up,
            response_time_ms=100,
            status_code=200 if is_up else 500,
            error="",
        )

        MonitorCheck.objects.filter(pk=check.pk).update(
            checked_at=checked_at
        )

        check.refresh_from_db()
        return check

    def create_compressed(self, monitor, day, total, up):
        """
        Creates a compressed record with calculated uptime.
        """
        down = total - up
        percentage = round(up / total * 100, 2)

        return MonitorStorageCompressed.objects.create(
            monitor=monitor,
            checked_at=day,
            total_count=total,
            up_count=up,
            down_count=down,
            uptime_percentage=percentage,
        )

    # ---------------------------------------------------------
    # Basic response
    # ---------------------------------------------------------

    def test_empty_response(self):
        """
        Returns an empty response if no checks exist.
        """
        response = build_uptime_response(self.monitor, days=3)

        self.assertEqual(
            response["monitor"]["id"],
            self.monitor.id,
        )
        self.assertEqual(
            response["monitor"]["name"],
            self.monitor.name,
        )

        self.assertIsNone(response["current"])

        self.assertEqual(response["uptime"]["period_days"], 3)
        self.assertIsNone(response["uptime"]["percentage"])

        self.assertEqual(len(response["uptime"]["days"]), 3)

        for day in response["uptime"]["days"]:
            self.assertEqual(day["status"], "no_data")
            self.assertIsNone(day["percentage"])
            self.assertEqual(day["checks_total"], 0)
            self.assertEqual(day["checks_up"], 0)

    def test_monitor_information(self):
        """
        Returns the correct monitor information.
        """
        response = build_uptime_response(self.monitor, days=3)

        self.assertEqual(
            response["monitor"],
            {
                "id": self.monitor.id,
                "name": self.monitor.name,
                "check_type": self.monitor.check_type,
                "url": self.monitor.url,
            },
        )

    # ---------------------------------------------------------
    # Current status
    # ---------------------------------------------------------

    def test_current_status(self):
        """
        Uses the latest check for the current status.
        """
        today = self.now.date()

        self.create_check(self.monitor, today, True, hour=10)
        latest = self.create_check(
            self.monitor, today, False, hour=14
        )

        response = build_uptime_response(self.monitor, days=3)

        current = response["current"]
        latest.refresh_from_db()

        self.assertFalse(current["is_up"])
        self.assertEqual(current["status"], "degraded")
        self.assertEqual(current["response_time_ms"], 100)
        self.assertEqual(current["status_code"], 500)
        self.assertEqual(current["checked_at"], latest.checked_at)

    def test_current_status_uses_only_latest_12_checks(self):
        """
        The current status is determined by the latest 12 checks.
        """
        today = self.now.date()

        # 8 older failed checks
        for minute in range(8):
            self.create_check(
                self.monitor, today, False,
                hour=1, minute=minute
            )

        # 12 latest successful checks
        for minute in range(12):
            self.create_check(
                self.monitor, today, True,
                hour=2, minute=minute
            )

        response = build_uptime_response(self.monitor, days=3)

        self.assertEqual(response["current"]["status"], "up")
        self.assertTrue(response["current"]["is_up"])

    # ---------------------------------------------------------
    # Uncompressed checks
    # ---------------------------------------------------------

    def test_daily_uncompressed_checks(self):
        """
        Aggregates uncompressed checks correctly.
        """
        today = self.now.date()

        self.create_check(self.monitor, today, True)
        self.create_check(self.monitor, today, True)
        self.create_check(self.monitor, today, False)

        response = build_uptime_response(self.monitor, days=3)

        today_data = response["uptime"]["days"][-1]

        self.assertEqual(today_data["date"], today)
        self.assertEqual(today_data["status"], "degraded")
        self.assertEqual(today_data["percentage"], 66.67)
        self.assertEqual(today_data["checks_total"], 3)
        self.assertEqual(today_data["checks_up"], 2)

        self.assertEqual(
            response["uptime"]["percentage"], 66.67
        )

    # ---------------------------------------------------------
    # Compressed checks
    # ---------------------------------------------------------

    def test_daily_compressed_checks(self):
        """
        Uses compressed records for daily uptime information.
        """
        yesterday = self.now.date() - timedelta(days=1)

        self.create_compressed(
            self.monitor,
            yesterday,
            total=10,
            up=8,
        )

        response = build_uptime_response(self.monitor, days=3)

        yesterday_data = response["uptime"]["days"][1]

        self.assertEqual(yesterday_data["date"], yesterday)
        self.assertEqual(yesterday_data["status"], "partial_outage")
        self.assertEqual(yesterday_data["percentage"], 80.0)
        self.assertEqual(yesterday_data["checks_total"], 10)
        self.assertEqual(yesterday_data["checks_up"], 8)

        self.assertEqual(
            response["uptime"]["percentage"], 80.0
        )

    # ---------------------------------------------------------
    # Mixed compressed and uncompressed checks
    # ---------------------------------------------------------

    def test_uncompressed_checks_take_precedence(self):
        """
        Uncompressed data takes precedence over compressed data
        when both exist for the same day.
        """
        yesterday = self.now.date() - timedelta(days=1)

        self.create_compressed(
            self.monitor,
            yesterday,
            total=100,
            up=50,
        )

        self.create_check(self.monitor, yesterday, True)
        self.create_check(self.monitor, yesterday, True)

        response = build_uptime_response(self.monitor, days=3)

        yesterday_data = response["uptime"]["days"][1]

        self.assertEqual(yesterday_data["checks_total"], 2)
        self.assertEqual(yesterday_data["checks_up"], 2)
        self.assertEqual(yesterday_data["percentage"], 100.0)
        self.assertEqual(yesterday_data["status"], "up")

    # ---------------------------------------------------------
    # Date range and monitor isolation
    # ---------------------------------------------------------

    def test_checks_outside_period_are_ignored(self):
        """
        Checks older than the requested period are ignored.
        """
        old_day = self.now.date() - timedelta(days=10)
        today = self.now.date()

        self.create_check(self.monitor, old_day, False)
        self.create_check(self.monitor, today, True)

        response = build_uptime_response(self.monitor, days=3)

        self.assertEqual(
            response["uptime"]["percentage"], 100.0
        )
        self.assertEqual(
            response["uptime"]["days"][-1]["checks_total"], 1
        )

    def test_other_monitor_checks_are_ignored(self):
        """
        Checks belonging to other monitors are ignored.
        """
        today = self.now.date()

        self.create_check(self.monitor, today, True)
        self.create_check(self.other_monitor, today, False)

        response = build_uptime_response(self.monitor, days=3)

        self.assertEqual(
            response["uptime"]["percentage"], 100.0
        )
        self.assertEqual(
            response["current"]["status"], "up"
        )
