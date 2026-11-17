
from datetime import date, datetime, time, timedelta

from django.test import TestCase
from django.utils import timezone

from unittest.mock import patch

from monitoring.models import Monitor, MonitorCheck, MonitorStorageCompressed
from monitoring.services import (
    compress_a_day_of_monitor_checks,
    compress_and_delete_day,
    delete_a_day_of_monitor_checks,
)


class MonitorCompressionTests(TestCase):

    def setUp(self):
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

        self.test_date = date(2024, 1, 1)

    def create_check(self, monitor, day, is_up=True, hour=12):
        """
        Creates a MonitorCheck with a specific timestamp.
        """
        checked_at = timezone.make_aware(
            datetime.combine(day, time(hour=hour))
        )

        check = MonitorCheck.objects.create(
            monitor=monitor,
            is_up=is_up,
            response_time_ms=100,
            status_code=200 if is_up else 500,
            error="",
        )

        # Override checked_at because auto_now_add may ignore
        # the value supplied during object creation.
        MonitorCheck.objects.filter(pk=check.pk).update(
            checked_at=checked_at
        )

        return check

    # ---------------------------------------------------------
    # compress_a_day_of_monitor_checks
    # ---------------------------------------------------------

    def test_compress_mixed_checks(self):
        """
        Compresses successful and failed checks correctly.
        """
        self.create_check(self.monitor, self.test_date, True)
        self.create_check(self.monitor, self.test_date, True)
        self.create_check(self.monitor, self.test_date, True)
        self.create_check(self.monitor, self.test_date, False)

        result = compress_a_day_of_monitor_checks(
            self.monitor, self.test_date
        )

        self.assertEqual(result.total_count, 4)
        self.assertEqual(result.up_count, 3)
        self.assertEqual(result.down_count, 1)
        self.assertEqual(result.uptime_percentage, 75.0)

        self.assertEqual(
            MonitorStorageCompressed.objects.count(), 1
        )

    def test_compress_all_successful_checks(self):
        """
        Compresses a day where all checks were successful.
        """
        for _ in range(5):
            self.create_check(self.monitor, self.test_date, True)

        result = compress_a_day_of_monitor_checks(
            self.monitor, self.test_date
        )

        self.assertEqual(result.total_count, 5)
        self.assertEqual(result.up_count, 5)
        self.assertEqual(result.down_count, 0)
        self.assertEqual(result.uptime_percentage, 100.0)

    def test_compress_all_failed_checks(self):
        """
        Compresses a day where all checks failed.
        """
        for _ in range(5):
            self.create_check(self.monitor, self.test_date, False)

        result = compress_a_day_of_monitor_checks(
            self.monitor, self.test_date
        )

        self.assertEqual(result.total_count, 5)
        self.assertEqual(result.up_count, 0)
        self.assertEqual(result.down_count, 5)
        self.assertEqual(result.uptime_percentage, 0.0)

    def test_compress_without_checks(self):
        """
        Raises ValueError if no checks exist for the specified day.
        """
        with self.assertRaises(ValueError):
            compress_a_day_of_monitor_checks(
                self.monitor, self.test_date
            )

        self.assertEqual(
            MonitorStorageCompressed.objects.count(), 0
        )

    def test_existing_compressed_record(self):
        """
        Returns an existing compressed record instead of creating
        another one.
        """
        existing = MonitorStorageCompressed.objects.create(
            monitor=self.monitor,
            checked_at=self.test_date,
            total_count=10,
            up_count=8,
            down_count=2,
            uptime_percentage=80.0,
        )

        result = compress_a_day_of_monitor_checks(
            self.monitor, self.test_date
        )

        self.assertEqual(result.pk, existing.pk)
        self.assertEqual(
            MonitorStorageCompressed.objects.count(), 1
        )

    def test_compress_only_specified_day(self):
        """
        Only checks belonging to the specified day are compressed.
        """
        self.create_check(self.monitor, self.test_date, True)
        self.create_check(
            self.monitor, self.test_date + timedelta(days=1), True
        )
        self.create_check(self.other_monitor, self.test_date, True)

        result = compress_a_day_of_monitor_checks(
            self.monitor, self.test_date
        )

        self.assertEqual(result.total_count, 1)

    # ---------------------------------------------------------
    # delete_a_day_of_monitor_checks
    # ---------------------------------------------------------

    def test_delete_checks_of_specified_day(self):
        """
        Deletes all checks belonging to the specified day.
        """
        self.create_check(self.monitor, self.test_date, True)
        self.create_check(self.monitor, self.test_date, False)

        delete_a_day_of_monitor_checks(
            self.monitor, self.test_date
        )

        self.assertEqual(
            MonitorCheck.objects.filter(
                monitor=self.monitor
            ).count(),
            0,
        )

    def test_delete_only_specified_day_and_monitor(self):
        """
        Checks belonging to other days or monitors remain untouched.
        """
        self.create_check(self.monitor, self.test_date, True)

        self.create_check(
            self.monitor, self.test_date + timedelta(days=1), True
        )

        self.create_check(
            self.other_monitor, self.test_date, True
        )

        delete_a_day_of_monitor_checks(
            self.monitor, self.test_date
        )

        self.assertEqual(MonitorCheck.objects.count(), 2)

        self.assertEqual(
            MonitorCheck.objects.filter(
                monitor=self.monitor
            ).count(),
            1,
        )

        self.assertEqual(
            MonitorCheck.objects.filter(
                monitor=self.other_monitor
            ).count(),
            1,
        )

    # ---------------------------------------------------------
    # compress_and_delete_day
    # ---------------------------------------------------------

    def test_compress_and_delete_day(self):
        """
        Compresses checks and deletes the original records.
        """
        self.create_check(self.monitor, self.test_date, True)
        self.create_check(self.monitor, self.test_date, True)
        self.create_check(self.monitor, self.test_date, False)

        compress_and_delete_day(
            self.monitor, self.test_date
        )

        compressed = MonitorStorageCompressed.objects.get(
            monitor=self.monitor,
            checked_at=self.test_date,
        )

        self.assertEqual(compressed.total_count, 3)
        self.assertEqual(compressed.up_count, 2)
        self.assertEqual(compressed.down_count, 1)
        self.assertEqual(compressed.uptime_percentage, 66.67)

        self.assertEqual(
            MonitorCheck.objects.filter(
                monitor=self.monitor
            ).count(),
            0,
        )

    def test_compress_and_delete_without_checks(self):
        """
        Does not delete anything if compression fails.
        """
        with self.assertRaises(ValueError):
            compress_and_delete_day(
                self.monitor, self.test_date
            )

        self.assertEqual(MonitorCheck.objects.count(), 0)
        self.assertEqual(
            MonitorStorageCompressed.objects.count(), 0
        )

    @patch(
        "monitoring.services.compress_and_delete.delete_a_day_of_monitor_checks"
    )
    def test_compress_and_delete_rolls_back_on_delete_error(self, mock_delete):
        """
        Rolls back the compression if deleting the original checks fails.
        """
        self.create_check(self.monitor, self.test_date, True)
        self.create_check(self.monitor, self.test_date, True)
        self.create_check(self.monitor, self.test_date, False)

        mock_delete.side_effect = RuntimeError("Deletion failed")

        with self.assertRaises(RuntimeError):
            compress_and_delete_day(self.monitor, self.test_date)

        # The compressed record must have been rolled back.
        self.assertEqual(
            MonitorStorageCompressed.objects.filter(
                monitor=self.monitor,
                checked_at=self.test_date,
            ).count(),
            0,
        )

        # The original checks must still exist.
        self.assertEqual(
            MonitorCheck.objects.filter(
                monitor=self.monitor,
            ).count(),
            3,
        )
