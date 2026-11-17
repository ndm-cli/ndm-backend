from unittest.mock import patch, MagicMock

import redis
import requests
from django.test import TestCase

from monitoring.models import Monitor, MonitorCheck
from monitoring.services.check import (
    check_monitor_master,
    check_monitor_http,
    check_monitor_redis,
)

class HTTPMonitorTests(TestCase):

    def setUp(self):
        self.monitor = Monitor.objects.create(
            name="Test HTTP",
            check_type=Monitor.CheckType.HTTP,
            url="https://example.com",
            expected_status_code=200,
            timeout=5,
        )

    @patch("monitoring.services.check.requests.get")
    def test_successful_check(self, mock_get):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_get.return_value = mock_response

        result = check_monitor_http(self.monitor)

        self.assertTrue(result.is_up)
        self.assertEqual(result.status_code, 200)
        self.assertIsNotNone(result.response_time_ms)
        self.assertEqual(result.error, "")

        self.assertEqual(MonitorCheck.objects.count(), 1)

    @patch("monitoring.services.check.requests.get")
    def test_unexpected_status_code(self, mock_get):
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_get.return_value = mock_response

        result = check_monitor_http(self.monitor)

        self.assertFalse(result.is_up)
        self.assertEqual(result.status_code, 500)
        self.assertEqual(result.error, "")

    @patch("monitoring.services.check.requests.get")
    def test_connection_error(self, mock_get):
        mock_get.side_effect = requests.ConnectionError("Connection failed")

        result = check_monitor_http(self.monitor)

        self.assertFalse(result.is_up)
        self.assertIsNone(result.status_code)
        self.assertIsNone(result.response_time_ms)
        self.assertEqual(result.error, "Connection failed")

class RedisMonitorTests(TestCase):

    def setUp(self):
        self.monitor = Monitor.objects.create(
            name="Test Redis",
            check_type=Monitor.CheckType.REDIS,
            url="redis://localhost:6379",
            timeout=5,
        )

    @patch("monitoring.services.check.redis.Redis.from_url")
    def test_successful_check(self, mock_from_url):
        mock_client = MagicMock()
        mock_client.ping.return_value = True
        mock_from_url.return_value = mock_client

        result = check_monitor_redis(self.monitor)

        self.assertTrue(result.is_up)
        self.assertIsNone(result.status_code)
        self.assertIsNotNone(result.response_time_ms)
        self.assertEqual(result.error, "")

        mock_client.close.assert_called_once()

        self.assertEqual(MonitorCheck.objects.count(), 1)

    @patch("monitoring.services.check.redis.Redis.from_url")
    def test_redis_connection_error(self, mock_from_url):
        mock_client = MagicMock()
        mock_client.ping.side_effect = redis.exceptions.ConnectionError(
            "Redis unavailable"
        )
        mock_from_url.return_value = mock_client

        result = check_monitor_redis(self.monitor)

        self.assertFalse(result.is_up)
        self.assertIsNone(result.response_time_ms)
        self.assertEqual(result.error, "Redis unavailable")

        mock_client.close.assert_called_once()

class MasterMonitorTests(TestCase):

    def setUp(self):
        self.monitor = Monitor.objects.create(
            name="Test Master",
            check_type=Monitor.CheckType.HTTP,
            url="https://example.com",
            expected_status_code=200,
            timeout=5,
        )

    @patch("monitoring.services.check.requests.get")
    def test_successful_check(self, mock_get):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_get.return_value = mock_response

        result = check_monitor_master(self.monitor)

        self.assertTrue(result.is_up)
        self.assertEqual(result.status_code, 200)
        self.assertIsNotNone(result.response_time_ms)
        self.assertEqual(result.error, "")

        self.assertEqual(MonitorCheck.objects.count(), 1)