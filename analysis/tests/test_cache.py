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

    def test_cache_miss(self):
        result = get_cached_analysis(
            package=self.package,
            version=self.version,
        )

        self.assertIsNone(result)

    def test_save_and_get_analysis(self):
        save_analysis(
            package=self.package,
            version=self.version,
            result=self.result,
            duration_ms=self.duration_ms,
        )

        cached = get_cached_analysis(
            package=self.package,
            version=self.version,
        )

        self.assertIsNotNone(cached)
        self.assertEqual(cached["package"], self.package)
        self.assertEqual(cached["version"], self.version)
        self.assertTrue(cached["cached"])
        self.assertEqual(cached["analysis"], self.result)
        self.assertEqual(cached["duration_ms"], self.duration_ms)

    def test_save_analysis_creates_database_entry(self):
        save_analysis(
            package=self.package,
            version=self.version,
            result=self.result,
            duration_ms=self.duration_ms,
        )

        self.assertTrue(
            Analysis.objects.filter(
                package=self.package,
                version=self.version,
            ).exists()
        )

    def test_save_analysis_updates_existing_entry(self):
        save_analysis(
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

        save_analysis(
            package=self.package,
            version=self.version,
            result=updated_result,
            duration_ms=250,
        )

        self.assertEqual(
            Analysis.objects.count(),
            1,
        )

        analysis = Analysis.objects.get(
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

    def test_cached_analysis_contains_correct_metadata(self):
        save_analysis(
            package=self.package,
            version=self.version,
            result=self.result,
            duration_ms=self.duration_ms,
        )

        cached = get_cached_analysis(
            package=self.package,
            version=self.version,
        )

        self.assertTrue(cached["cached"])
        self.assertIsNotNone(cached["created_at"])
        self.assertEqual(
            cached["duration_ms"],
            self.duration_ms,
        )