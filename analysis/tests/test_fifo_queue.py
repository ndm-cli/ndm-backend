from unittest.mock import AsyncMock, MagicMock, patch

from django.test import SimpleTestCase

from analysis.services.fifo_queue import (
    try_claim_slot_or_enqueue,
    wait_for_analysis_slot,
)


class FifoQueueTests(SimpleTestCase):
    def test_try_claim_slot_or_enqueue_claims_slot_when_queue_is_empty(self):
        queue_guard = MagicMock()
        queue_guard.__enter__.return_value = None
        queue_guard.__exit__.return_value = None
        slot_lock = MagicMock()

        with (
            patch("analysis.services.fifo_queue.cache.lock", return_value=queue_guard),
            patch("analysis.services.fifo_queue.queue_length", return_value=0),
            patch("analysis.services.fifo_queue.acquire_analysis_slot", return_value=slot_lock) as mock_acquire_slot,
            patch("analysis.services.fifo_queue.queue_analysis_job") as mock_enqueue,
        ):
            result = try_claim_slot_or_enqueue(
                "job-1",
                {"package": "express", "version": "5.1.0"},
            )

        self.assertEqual(result["status"], "direct")
        self.assertEqual(result["slot_lock"], slot_lock)
        mock_acquire_slot.assert_called_once_with()
        mock_enqueue.assert_not_called()

    def test_try_claim_slot_or_enqueue_queues_when_jobs_are_pending(self):
        queue_guard = MagicMock()
        queue_guard.__enter__.return_value = None
        queue_guard.__exit__.return_value = None

        with (
            patch("analysis.services.fifo_queue.cache.lock", return_value=queue_guard),
            patch("analysis.services.fifo_queue.queue_length", return_value=1),
            patch("analysis.services.fifo_queue.queue_analysis_job", return_value=True) as mock_enqueue,
            patch("analysis.services.fifo_queue.acquire_analysis_slot") as mock_acquire_slot,
        ):
            result = try_claim_slot_or_enqueue(
                "job-2",
                {"package": "express", "version": "5.1.0"},
            )

        self.assertEqual(result["status"], "queued")
        self.assertEqual(result["job_id"], "job-2")
        mock_enqueue.assert_called_once_with(
            "job-2",
            {"package": "express", "version": "5.1.0"},
        )
        mock_acquire_slot.assert_not_called()

    def test_try_claim_slot_or_enqueue_rejects_when_queue_is_full(self):
        queue_guard = MagicMock()
        queue_guard.__enter__.return_value = None
        queue_guard.__exit__.return_value = None

        with (
            patch("analysis.services.fifo_queue.cache.lock", return_value=queue_guard),
            patch("analysis.services.fifo_queue.queue_length", return_value=0),
            patch("analysis.services.fifo_queue.acquire_analysis_slot", return_value=None),
            patch("analysis.services.fifo_queue.queue_analysis_job", return_value=False) as mock_enqueue,
        ):
            result = try_claim_slot_or_enqueue(
                "job-3",
                {"package": "express", "version": "5.1.0"},
            )

        self.assertEqual(result["status"], "queue_full")
        self.assertEqual(result["job_id"], "job-3")
        mock_enqueue.assert_called_once_with(
            "job-3",
            {"package": "express", "version": "5.1.0"},
        )

    async def test_wait_for_analysis_slot_respects_fifo_head_and_claims_slot(self):
        slot_lock = MagicMock()

        async def fake_to_thread(func, *args, **kwargs):
            return func(*args, **kwargs)

        with (
            patch("analysis.services.fifo_queue.asyncio.to_thread", side_effect=fake_to_thread),
            patch("analysis.services.fifo_queue.asyncio.sleep", new=AsyncMock()),
            patch("analysis.services.fifo_queue.time.monotonic", side_effect=[0.0, 0.0, 0.1, 0.1]),
            patch("analysis.services.fifo_queue.queue_front_job_id", return_value="job-4"),
            patch("analysis.services.fifo_queue.acquire_analysis_slot", return_value=slot_lock) as mock_acquire,
            patch("analysis.services.fifo_queue.reserve_queue_head", return_value=True) as mock_reserve,
        ):
            result = await wait_for_analysis_slot("job-4", timeout=0.05)

        self.assertIs(result, slot_lock)
        mock_acquire.assert_called_once_with()
        mock_reserve.assert_called_once_with("job-4")

    async def test_wait_for_analysis_slot_times_out_when_no_slot_is_available(self):
        async def fake_to_thread(func, *args, **kwargs):
            return func(*args, **kwargs)

        with (
            patch("analysis.services.fifo_queue.asyncio.to_thread", side_effect=fake_to_thread),
            patch("analysis.services.fifo_queue.asyncio.sleep", new=AsyncMock()),
            patch("analysis.services.fifo_queue.time.monotonic", side_effect=[0.0, 0.0, 0.01]),
            patch("analysis.services.fifo_queue.queue_front_job_id", return_value="job-5"),
            patch("analysis.services.fifo_queue.acquire_analysis_slot", return_value=None),
            patch("analysis.services.fifo_queue.reserve_queue_head") as mock_reserve,
            patch("analysis.services.fifo_queue._cleanup_waiting_job") as mock_cleanup,
        ):
            result = await wait_for_analysis_slot("job-5", timeout=0.01)

        self.assertIsNone(result)
        mock_reserve.assert_not_called()
        mock_cleanup.assert_called_once_with("job-5")

    async def test_wait_for_analysis_slot_releases_slot_when_head_changes_before_pop(self):
        slot_lock = MagicMock()

        async def fake_to_thread(func, *args, **kwargs):
            return func(*args, **kwargs)

        with (
            patch("analysis.services.fifo_queue.asyncio.to_thread", side_effect=fake_to_thread),
            patch("analysis.services.fifo_queue.asyncio.sleep", new=AsyncMock()),
            patch("analysis.services.fifo_queue.time.monotonic", side_effect=[0.0, 0.0, 0.01]),
            patch("analysis.services.fifo_queue.queue_front_job_id", return_value="job-7"),
            patch("analysis.services.fifo_queue.acquire_analysis_slot", return_value=slot_lock),
            patch("analysis.services.fifo_queue.reserve_queue_head", return_value=False) as mock_reserve,
            patch("analysis.services.fifo_queue.release_analysis_slot") as mock_release,
            patch("analysis.services.fifo_queue._cleanup_waiting_job") as mock_cleanup,
        ):
            result = await wait_for_analysis_slot("job-7", timeout=0.01)

        self.assertIsNone(result)
        mock_reserve.assert_called_once_with("job-7")
        mock_release.assert_called_once_with(slot_lock)
        mock_cleanup.assert_called_once_with("job-7")

    async def test_wait_for_analysis_slot_cleans_up_on_timeout(self):
        async def fake_to_thread(func, *args, **kwargs):
            return func(*args, **kwargs)

        with (
            patch("analysis.services.fifo_queue.asyncio.to_thread", side_effect=fake_to_thread),
            patch("analysis.services.fifo_queue.asyncio.sleep", new=AsyncMock()),
            patch("analysis.services.fifo_queue.time.monotonic", side_effect=[0.0, 0.1]),
            patch("analysis.services.fifo_queue.queue_front_job_id", return_value="other-job"),
            patch("analysis.services.fifo_queue._cleanup_waiting_job") as mock_cleanup,
        ):
            result = await wait_for_analysis_slot("job-6", timeout=0.01)

        self.assertIsNone(result)
        mock_cleanup.assert_called_once_with("job-6")
