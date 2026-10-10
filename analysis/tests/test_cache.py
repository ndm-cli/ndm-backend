from django.test import TestCase

from analysis.models import Analysis
from analysis.services.cache import (
    get_cached_analysis,
    save_analysis,
)


class CacheTests(TestCase):

    def setUp(self):
        self.package = "express"
        self.version = "5.1.0"
        self.duration_ms = 183

        self.result = {
            "status": "success",
            "scores": {
                "overall": 18,
                "filesystem": 20,
                "network": 30,
                "processes": 50,
                "secrets": 0,
            },
        }

    async def test_cache_miss(self):
        result = await get_cached_analysis(
            package=self.package,
            version=self.version,
        )

        self.assertIsNone(result)

    async def test_save_and_get_analysis(self):
        await save_analysis(
            package=self.package,
            version=self.version,
            result=self.result,
            duration_ms=self.duration_ms,
        )

        cached = await get_cached_analysis(
            package=self.package,
            version=self.version,
        )

        self.assertIsNotNone(cached)
        self.assertEqual(cached["package"], self.package)
        self.assertEqual(cached["version"], self.version)
        self.assertTrue(cached["cached"])
        self.assertEqual(cached["analysis"], self.result)
        self.assertEqual(cached["duration_ms"], self.duration_ms)

    async def test_save_analysis_creates_database_entry(self):
        await save_analysis(
            package=self.package,
            version=self.version,
            result=self.result,
            duration_ms=self.duration_ms,
        )

        self.assertTrue(
            await Analysis.objects.filter(
                package=self.package,
                version=self.version,
            ).aexists()
        )

    async def test_save_analysis_updates_existing_entry(self):
        await save_analysis(
            package=self.package,
            version=self.version,
            result=self.result,
            duration_ms=self.duration_ms,
        )

        updated_result = {
            "status": "success",
            "scores": {
                "overall": 25,
            },
        }

        await save_analysis(
            package=self.package,
            version=self.version,
            result=updated_result,
            duration_ms=250,
        )

        self.assertEqual(
            await Analysis.objects.acount(),
            1,
        )

        analysis = await Analysis.objects.aget(
            package=self.package,
            version=self.version,
        )

        self.assertEqual(
            analysis.result,
            updated_result,
        )
        self.assertEqual(
            analysis.duration_ms,
            250,
        )

    async def test_cached_analysis_contains_correct_metadata(self):
        await save_analysis(
            package=self.package,
            version=self.version,
            result=self.result,
            duration_ms=self.duration_ms,
        )

        cached = await get_cached_analysis(
            package=self.package,
            version=self.version,
        )

        self.assertTrue(cached["cached"])
        self.assertIsNotNone(cached["created_at"])
        self.assertEqual(
            cached["duration_ms"],
            self.duration_ms,
        )