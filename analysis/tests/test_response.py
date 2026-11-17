from datetime import datetime

from django.test import SimpleTestCase

from analysis.services.response import build_response


class ResponseBuilderTests(SimpleTestCase):
    def test_build_response(self):
        package = "express"
        version = "5.1.0"
        analysis = {
            "analysis": {"some": "result"},
        }
        cached = True
        created_at = datetime.now()
        duration = 150

        response = build_response(
            package=package,
            version=version,
            analysis=analysis,
            cached=cached,
            created_at=created_at,
            duration_ms=duration,
        )

        self.assertEqual(response["package"], package)
        self.assertEqual(response["version"], version)
        self.assertEqual(response["analysis"], analysis)
        self.assertTrue(response["cached"])
        self.assertEqual(response["created_at"], created_at.isoformat())
        self.assertEqual(response["duration_ms"], duration)
