from unittest.mock import AsyncMock, MagicMock, patch

from django.test import SimpleTestCase

from analysis.job import process_analysis_job


class ProcessAnalysisJobTests(SimpleTestCase):
    async def test_rechecks_cache_after_acquiring_package_lock(self):
        lock = MagicMock()
        cached_analysis = {
            "package": "express",
            "version": "5.1.0",
            "cached": True,
        }

        with (
            patch("analysis.job.package_analysis_lock", return_value=lock),
            patch("analysis.job.get_cached_analysis", new_callable=AsyncMock, return_value=cached_analysis),
            patch("analysis.job.package_analysis_unlock") as unlock,
            patch("analysis.job.store_job_result") as store_result,
            patch("analysis.job.store_job_status") as store_status,
            patch("analysis.job.analyze_package", new_callable=AsyncMock) as analyze,
            patch("analysis.job.try_claim_slot_or_enqueue") as claim_slot,
        ):
            await process_analysis_job(
                job_id="job-1",
                package="express",
                version="5.1.0",
                lock_key="lock:express@5.1.0",
                complete_key="express@5.1.0:complete",
            )

        unlock.assert_called_once_with(lock=lock, complete_key="express@5.1.0:complete")
        store_result.assert_called_once_with("job-1", cached_analysis)
        store_status.assert_called_once_with("job-1", "complete")
        analyze.assert_not_awaited()
        claim_slot.assert_not_called()
