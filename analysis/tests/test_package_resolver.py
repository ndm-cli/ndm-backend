from unittest.mock import AsyncMock, patch

import httpx
from django.test import SimpleTestCase
from rest_framework.exceptions import ValidationError

from analysis.services.package_resolver import resolve_package


class PackageResolverTests(SimpleTestCase):
    @patch(
        "analysis.services.package_resolver.httpx.AsyncClient.get",
        new_callable=AsyncMock,
    )
    async def test_resolves_latest_version(self, mock_get):
        mock_get.return_value = httpx.Response(
            200,
            json={
                "name": "express",
                "dist-tags": {
                    "latest": "5.1.0",
                },
            },
            request=httpx.Request(
                "GET",
                "https://registry.npmjs.org/express",
            ),
        )

        result = await resolve_package("express")

        self.assertEqual(
            result,
            {
                "package": "express",
                "version": "5.1.0",
            },
        )

        mock_get.assert_awaited_once_with(
            "https://registry.npmjs.org/express",
            timeout=10,
        )

    @patch(
        "analysis.services.package_resolver.httpx.AsyncClient.get",
        new_callable=AsyncMock,
    )
    async def test_resolves_requested_version(self, mock_get):
        mock_get.return_value = httpx.Response(
            200,
            json={
                "dist-tags": {"latest": "5.1.0"},
                "versions": {
                    "5.0.0": {},
                    "5.1.0": {},
                },
            },
            request=httpx.Request(
                "GET",
                "https://registry.npmjs.org/express",
            ),
        )

        result = await resolve_package(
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

    @patch(
        "analysis.services.package_resolver.httpx.AsyncClient.get",
        new_callable=AsyncMock,
    )
    async def test_rejects_nonexistent_version(self, mock_get):
        mock_get.return_value = httpx.Response(
            200,
            json={
                "dist-tags": {
                    "latest": "5.1.0",
                },
                "versions": {
                    "5.0.0": {},
                    "5.1.0": {},
                },
            },
            request=httpx.Request(
                "GET",
                "https://registry.npmjs.org/express",
            ),
        )

        with self.assertRaises(ValidationError):
            await resolve_package(
                "express",
                "999.999.999",
            )

    @patch(
        "analysis.services.package_resolver.httpx.AsyncClient.get",
        new_callable=AsyncMock,
    )
    async def test_rejects_nonexistent_package(self, mock_get):
        mock_get.return_value = httpx.Response(
            404,
            request=httpx.Request(
                "GET",
                "https://registry.npmjs.org/this-package-does-not-exist",
            ),
        )

        with self.assertRaises(ValidationError):
            await resolve_package("this-package-does-not-exist")

    @patch(
        "analysis.services.package_resolver.httpx.AsyncClient.get",
        new_callable=AsyncMock,
    )
    async def test_raises_for_unexpected_http_error(self, mock_get):
        mock_get.return_value = httpx.Response(
            500,
            request=httpx.Request(
                "GET",
                "https://registry.npmjs.org/express",
            ),
        )

        with self.assertRaises(httpx.HTTPStatusError):
            await resolve_package("express")

    @patch(
        "analysis.services.package_resolver.httpx.AsyncClient.get",
        new_callable=AsyncMock,
    )
    async def test_requests_correct_package(self, mock_get):
        mock_get.return_value = httpx.Response(
            200,
            json={
                "dist-tags": {
                    "latest": "5.1.0",
                },
                "versions": {
                    "5.1.0": {},
                },
            },
            request=httpx.Request(
                "GET",
                "https://registry.npmjs.org/express",
            ),
        )

        await resolve_package("express")

        mock_get.assert_awaited_once_with(
            "https://registry.npmjs.org/express",
            timeout=10,
        )
