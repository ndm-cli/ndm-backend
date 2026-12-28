# Create your tests here.

from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


class BackendModeEndpointTests(APITestCase):
    URL = reverse("backend-mode")  # Adjust to your URL name

    @override_settings(COLLECTOR_MODE=True, DELETE_LOGS=False)
    def test_collector_mode_enabled(self):
        response = self.client.get(self.URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data,
            {
                "collector_mode": True,
                "delete_logs": False,
            },
        )

    @override_settings(COLLECTOR_MODE=False, DELETE_LOGS=True)
    def test_delete_logs_enabled(self):
        response = self.client.get(self.URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data,
            {
                "collector_mode": False,
                "delete_logs": True,
            },
        )

    @override_settings(COLLECTOR_MODE=False, DELETE_LOGS=False)
    def test_both_modes_disabled(self):
        response = self.client.get(self.URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data,
            {
                "collector_mode": False,
                "delete_logs": False,
            },
        )

    @override_settings(COLLECTOR_MODE=True, DELETE_LOGS=True)
    def test_collector_mode_overrides_delete_logs(self):
        response = self.client.get(self.URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data,
            {
                "collector_mode": True,
                "delete_logs": False,
            },
        )
