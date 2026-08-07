from unittest.mock import Mock, patch

from django.test import SimpleTestCase
from requests import HTTPError
from rest_framework.exceptions import ValidationError

from analysis.services.package_resolver import resolve_package


class PackageResolverTests(SimpleTestCase):

    @patch("analysis.services.package_resolver.requests.get")
    def test_resolves_latest_version(self, mock_get):
        mock_get.return_value = Mock(
            status_code=200,
            json=lambda: {
                "dist-tags": {
                    "latest": "5.1.0",
                },
                "versions": {
                    "5.0.0": {},
                    "5.1.0": {},
                },
            },
        )

        result = resolve_package("express")

        self.assertEqual(
            result,
            {
                "package": "express",
                "version": "5.1.0",
            },
        )

    @patch("analysis.services.package_resolver.requests.get")
    def test_resolves_requested_version(self, mock_get):
        mock_get.return_value = Mock(
            status_code=200,
            json=lambda: {
                "dist-tags": {
                    "latest": "5.1.0",
                },
                "versions": {
                    "5.0.0": {},
                    "5.1.0": {},
                },
            },
        )

        result = resolve_package(
            "express",
            "5.0.0",
        )

        self.assertEqual(
            result,
            {
                "package": "express",
                "version": "5.0.0",
            },
        )

    @patch("analysis.services.package_resolver.requests.get")
    def test_rejects_nonexistent_version(self, mock_get):
        mock_get.return_value = Mock(
            status_code=200,
            json=lambda: {
                "dist-tags": {
                    "latest": "5.1.0",
                },
                "versions": {
                    "5.0.0": {},
                    "5.1.0": {},
                },
            },
        )

        with self.assertRaises(ValidationError):
            resolve_package(
                "express",
                "999.999.999",
            )

    @patch("analysis.services.package_resolver.requests.get")
    def test_rejects_nonexistent_package(self, mock_get):
        mock_get.return_value = Mock(
            status_code=404,
        )

        with self.assertRaises(ValidationError):
            resolve_package("this-package-does-not-exist")

    @patch("analysis.services.package_resolver.requests.get")
    def test_raises_for_unexpected_http_error(self, mock_get):
        mock_response = Mock(
            status_code=500,
        )
        mock_response.raise_for_status.side_effect = HTTPError(
            "Internal Server Error"
        )

        mock_get.return_value = mock_response

        with self.assertRaises(HTTPError):
            resolve_package("express")

    @patch("analysis.services.package_resolver.requests.get")
    def test_requests_correct_package(self, mock_get):
        mock_get.return_value = Mock(
            status_code=200,
            json=lambda: {
                "dist-tags": {
                    "latest": "5.1.0",
                },
                "versions": {
                    "5.1.0": {},
                },
            },
        )

        resolve_package("express")

        mock_get.assert_called_once_with(
            "https://registry.npmjs.org/express",
            timeout=10,
        )