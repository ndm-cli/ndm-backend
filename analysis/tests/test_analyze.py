from unittest.mock import patch, AsyncMock, MagicMock

from django.test import TestCase, AsyncClient

from analysis.models import Analysis

import asyncio

class AnalyzeAPIViewTests(TestCase):
    def setUp(self):
        self.client = AsyncClient()
        self.url = "/api/v1/analyze/"

        self.package = "express"
        self.version = "5.1.0"

        self.analysis_result = {
            "status": "success",
            "scores": {
                "overall": 18,
                "filesystem": 20,
                "network": 30,
                "processes": 50,
                "secrets": 0,
            },
            "summary": {
                "risk": "low",
                "recommendation": "Safe to use",
            },
            "timeline": [],
            "details": {},
        }

    @patch("analysis.views.process_analysis_job", new_callable=AsyncMock)
    @patch("analysis.views.resolve_package", new_callable=AsyncMock)
    async def test_analyze_package(
            self,
            mock_resolve,
            mock_process_job,
    ):
        mock_resolve.return_value = {
            "package": self.package,
            "version": self.version,
        }

        response = await self.client.post(
            self.url,
            {
                "package": self.package,
                "version": self.version,
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.data["status"], "started")
        self.assertIn("job_id", response.data)

        mock_resolve.assert_awaited_once_with(
            package=self.package,
            version=self.version,
        )

        # Allow the task created by asyncio.create_task() to run.
        await asyncio.sleep(0)

        mock_process_job.assert_awaited_once()

        kwargs = mock_process_job.await_args.kwargs

        self.assertEqual(kwargs["job_id"], response.data["job_id"])
        self.assertEqual(kwargs["package"], self.package)
        self.assertEqual(kwargs["version"], self.version)
        self.assertEqual(
            kwargs["lock_key"],
            f"lock:{self.package}@{self.version}",
        )
        self.assertEqual(
            kwargs["complete_key"],
            f"{self.package}@{self.version}:complete",
        )

    @patch(
        "analysis.views.resolve_package",
        new_callable=AsyncMock,
    )
    async def test_analysis_is_cached(
        self,
        mock_resolve,
    ):
        await Analysis.objects.acreate(
            package=self.package,
            version=self.version,
            result=self.analysis_result,
            duration_ms=183,
        )

        mock_resolve.return_value = {
            "package": self.package,
            "version": self.version,
        }

        response = await self.client.post(
            self.url,
            {
                "package": self.package,
                "version": self.version,
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(response.data["cached"])
        self.assertEqual(response.data["package"], self.package)
        self.assertEqual(response.data["version"], self.version)
        self.assertEqual(response.data["analysis"], self.analysis_result)

        mock_resolve.assert_awaited_once()

    async def test_package_is_required(self):
        response = await self.client.post(
            self.url,
            {},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)

    async def test_package_cannot_be_empty(self):
        response = await self.client.post(
            self.url,
            {
                "package": "   ",
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)