from unittest.mock import patch, AsyncMock, MagicMock

from django.test import TestCase, AsyncClient

from analysis.models import Analysis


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

    @patch("analysis.services.locks.cache.set", return_value=True)
    @patch("analysis.services.locks.cache.lock")
    @patch("analysis.views.save_analysis", new_callable=AsyncMock)
    @patch("analysis.views.resolve_package", new_callable=AsyncMock)
    @patch("analysis.views.analyze_package", new_callable=AsyncMock)
    async def test_analyze_package(
            self,
            mock_analyze,
            mock_resolve,
            mock_save_analysis,
            mock_cache_lock,
            mock_cache_set
    ):
        mock_resolve.return_value = {
            "package": self.package,
            "version": self.version,
        }

        mock_analyze.return_value = self.analysis_result

        queue_guard_lock = MagicMock()
        queue_guard_lock.__enter__.return_value = None
        queue_guard_lock.__exit__.return_value = None

        package_lock = MagicMock()
        package_lock.acquire.return_value = True

        slot_lock = MagicMock()
        slot_lock.acquire.return_value = True

        mock_cache_lock.side_effect = [
            package_lock,
            queue_guard_lock,
            slot_lock,
        ]

        response = await self.client.post(
            self.url,
            {
                "package": self.package,
                "version": self.version,
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["package"], self.package)
        self.assertEqual(response.data["version"], self.version)
        self.assertFalse(response.data["cached"])
        self.assertEqual(response.data["analysis"], self.analysis_result)

        mock_resolve.assert_awaited_once_with(
            package=self.package,
            version=self.version,
        )

        mock_analyze.assert_awaited_once_with(
            package=self.package,
            version=self.version,
        )

        self.assertEqual(mock_cache_lock.call_count, 3)

        mock_cache_lock.assert_any_call(
            "lock:express@5.1.0",
            timeout=120,
            thread_local=False,
        )

        mock_cache_lock.assert_any_call(
            "ndm:analysis:queue:gate",
            timeout=15,
            thread_local=False,
        )

        mock_cache_lock.assert_any_call(
            "ndm:analysis:slot:0",
            timeout=120,
            thread_local=False,
        )

        package_lock.acquire.assert_called_once_with(blocking=False)
        slot_lock.acquire.assert_called_once_with(blocking=False)

        package_lock.release.assert_called_once()
        slot_lock.release.assert_called_once()

    @patch(
        "analysis.views.resolve_package",
        new_callable=AsyncMock,
    )
    @patch(
        "analysis.views.analyze_package",
        new_callable=AsyncMock,
    )
    async def test_analysis_is_cached(
        self,
        mock_analyze,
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

        mock_analyze.assert_not_awaited()

    @patch("analysis.services.locks.cache.set", return_value=True)
    @patch("analysis.services.locks.cache.lock")
    @patch(
        "analysis.views.resolve_package",
        new_callable=AsyncMock,
    )
    @patch(
        "analysis.views.analyze_package",
        new_callable=AsyncMock,
    )
    async def test_analysis_is_saved_to_cache(
            self,
            mock_analyze,
            mock_resolve,
            mock_cache_lock,
            mock_cache_set
    ):
        mock_resolve.return_value = {
            "package": self.package,
            "version": self.version,
        }

        mock_analyze.return_value = self.analysis_result

        queue_guard_lock = MagicMock()
        queue_guard_lock.__enter__.return_value = None
        queue_guard_lock.__exit__.return_value = None

        package_lock = MagicMock()
        package_lock.acquire.return_value = True

        slot_lock = MagicMock()
        slot_lock.acquire.return_value = True

        mock_cache_lock.side_effect = [
            package_lock,
            queue_guard_lock,
            slot_lock,
        ]

        response = await self.client.post(
            self.url,
            {
                "package": self.package,
                "version": self.version,
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)

        analysis = await Analysis.objects.aget(
            package=self.package,
            version=self.version,
        )

        self.assertEqual(analysis.result, self.analysis_result)
        self.assertEqual(
            analysis.duration_ms,
            response.data["duration_ms"],
        )

        self.assertEqual(mock_cache_lock.call_count, 3)

        mock_cache_lock.assert_any_call(
            "lock:express@5.1.0",
            timeout=120,
            thread_local=False,
        )

        mock_cache_lock.assert_any_call(
            "ndm:analysis:queue:gate",
            timeout=15,
            thread_local=False,
        )

        mock_cache_lock.assert_any_call(
            "ndm:analysis:slot:0",
            timeout=120,
            thread_local=False,
        )

        package_lock.acquire.assert_called_once_with(blocking=False)
        slot_lock.acquire.assert_called_once_with(blocking=False)

        package_lock.release.assert_called_once()
        slot_lock.release.assert_called_once()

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