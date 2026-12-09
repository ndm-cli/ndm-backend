from unittest.mock import AsyncMock, MagicMock, patch

from django.test import SimpleTestCase, override_settings
from redis.exceptions import RedisError

from analysis.services.locks import (
    LOCK_WAITERS_KEY,
    LOCK_WAITERS_TTL,
    acquire_lock_waiter_slot,
    release_lock_waiter_slot,
)


class LockWaiterTests(SimpleTestCase):
    @override_settings(NDM_ANALYSIS_MAX_LOCK_WAITERS=2)
    def test_waiter_slots_are_capped_and_released(self):
        waiter_count = 0

        def fake_eval(script, num_keys, key, *args):
            nonlocal waiter_count
            self.assertEqual(num_keys, 1)
            self.assertEqual(key, LOCK_WAITERS_KEY)

            if "INCR" in script:
                self.assertIn("if current > tonumber(ARGV[1]) then", script)
                self.assertIn('redis.call("DECR", KEYS[1])', script)
                self.assertIn('redis.call("EXPIRE", KEYS[1], tonumber(ARGV[2]))', script)
                self.assertEqual(args, (2, LOCK_WAITERS_TTL))
                waiter_count += 1
                if waiter_count > 2:
                    waiter_count -= 1
                    return 0
                return 1

            self.assertIn("if current > 0 then", script)
            self.assertIn('redis.call("DECR", KEYS[1])', script)
            if waiter_count > 0:
                waiter_count -= 1
            return 1

        client = MagicMock()
        client.eval.side_effect = fake_eval

        with patch("analysis.services.locks.cache.client.get_client", return_value=client):
            self.assertTrue(acquire_lock_waiter_slot())
            self.assertTrue(acquire_lock_waiter_slot())
            self.assertFalse(acquire_lock_waiter_slot())
            self.assertEqual(waiter_count, 2)

            release_lock_waiter_slot()

            self.assertEqual(waiter_count, 1)
            self.assertTrue(acquire_lock_waiter_slot())
            self.assertEqual(waiter_count, 2)

        self.assertEqual(client.eval.call_count, 5)

    def test_release_waiter_slot_ignores_redis_error(self):
        client = MagicMock()
        client.eval.side_effect = RedisError("Redis unavailable")

        with patch(
            "analysis.services.locks.cache.client.get_client",
            return_value=client,
        ):
            release_lock_waiter_slot()

        client.eval.assert_called_once()

    async def test_rejects_excess_waiter_without_polling(self):
        async def run_sync(func, *args, **kwargs):
            return func(*args, **kwargs)

        with (
            patch("analysis.job.package_analysis_lock", return_value=None),
            patch("analysis.job.acquire_lock_waiter_slot", return_value=False) as acquire_slot,
            patch("analysis.job.release_lock_waiter_slot") as release_slot,
            patch("analysis.job.lock_wait", new_callable=AsyncMock) as lock_wait,
            patch("analysis.job.store_job_status") as store_status,
            patch("analysis.job.store_job_result") as store_result,
            patch("analysis.job.sync_to_async", side_effect=lambda func, **kwargs: lambda *a: run_sync(func, *a)),
        ):
            from analysis.job import process_analysis_job

            await process_analysis_job(
                job_id="job-rejected",
                package="express",
                version="5.1.0",
                lock_key="lock:express@5.1.0",
                complete_key="express@5.1.0:complete",
            )

        acquire_slot.assert_called_once_with()
        lock_wait.assert_not_awaited()
        release_slot.assert_not_called()
        store_status.assert_called_once_with("job-rejected", "queue_full")
        store_result.assert_called_once_with(
            "job-rejected",
            {"error": "Analysis queue is full. Please try again later."},
        )

    async def test_releases_admitted_waiter_slot_when_waiting_fails(self):
        async def run_sync(func, *args, **kwargs):
            return func(*args, **kwargs)

        with (
            patch("analysis.job.package_analysis_lock", return_value=None),
            patch("analysis.job.acquire_lock_waiter_slot", return_value=True) as acquire_slot,
            patch("analysis.job.release_lock_waiter_slot") as release_slot,
            patch(
                "analysis.job.lock_wait", new_callable=AsyncMock, side_effect=RuntimeError("Redis unavailable")
            ) as lock_wait,
            patch("analysis.job.store_job_status") as store_status,
            patch("analysis.job.store_job_result"),
            patch("analysis.job.sync_to_async", side_effect=lambda func, **kwargs: lambda *a: run_sync(func, *a)),
        ):
            from analysis.job import process_analysis_job

            await process_analysis_job(
                job_id="job-waiting",
                package="express",
                version="5.1.0",
                lock_key="lock:express@5.1.0",
                complete_key="express@5.1.0:complete",
            )

        acquire_slot.assert_called_once_with()
        lock_wait.assert_awaited_once_with(complete_key="express@5.1.0:complete")
        release_slot.assert_called_once_with()
        self.assertEqual(store_status.call_args_list[-1].args, ("job-waiting", "failed"))
