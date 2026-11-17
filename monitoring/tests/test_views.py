from monitoring.models import Monitor
from django.test import TestCase
from django.urls import reverse

class UptimeViewTests(TestCase):

    def setUp(self):
        self.monitor = Monitor.objects.create(
            name="Test Monitor",
            check_type=Monitor.CheckType.HTTP,
            url="https://example.com",
            expected_status_code=200,
            timeout=5,
        )

    def test_uptime_view_returns_template(self):
        response = self.client.get(reverse("uptime"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "uptime.html")

    def test_uptime_view_only_includes_enabled_monitors(self):
        disabled_monitor = Monitor.objects.create(
            name="Disabled Monitor",
            enabled=False,
            check_type=Monitor.CheckType.HTTP,
            url="https://example.com",
            expected_status_code=200,
            timeout=5,
        )

        response = self.client.get(reverse("uptime"))

        self.assertEqual(response.status_code, 200)

        uptimes = response.context["uptimes"]
        monitor_ids = [uptime["monitor"]["id"] for uptime in uptimes]

        self.assertIn(self.monitor.id, monitor_ids)
        self.assertNotIn(disabled_monitor.id, monitor_ids)

class UptimeAPIViewTests(TestCase):

    def setUp(self):
        self.monitor = Monitor.objects.create(
            name="Test Monitor",
            check_type=Monitor.CheckType.HTTP,
            url="https://example.com",
            expected_status_code=200,
            timeout=5,
        )

    def test_api_returns_200(self):
        response = self.client.get(reverse("api-uptime"))

        self.assertEqual(response.status_code, 200)

    def test_api_returns_enabled_monitors(self):
        disabled_monitor = Monitor.objects.create(
            name="Disabled Monitor",
            enabled=False,
            check_type=Monitor.CheckType.HTTP,
            url="https://example.com",
            expected_status_code=200,
            timeout=5,
        )

        response = self.client.get(reverse("api-uptime"))

        self.assertEqual(response.status_code, 200)

        monitor_ids = [
            uptime["monitor"]["id"]
            for uptime in response.data
        ]

        self.assertIn(self.monitor.id, monitor_ids)
        self.assertNotIn(disabled_monitor.id, monitor_ids)

    def test_api_returns_correct_response_structure(self):
        response = self.client.get(reverse("api-uptime"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

        uptime = response.data[0]

        self.assertIn("monitor", uptime)
        self.assertIn("current", uptime)
        self.assertIn("uptime", uptime)

        self.assertEqual(uptime["monitor"]["id"], self.monitor.id)
