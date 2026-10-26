import asyncio
import json
import time
from typing import Any, Dict, Optional

from asgiref.sync import sync_to_async
from django.conf import settings
from django.core.cache import cache

from analysis.services.limit_checker import acquire_analysis_slot


QUEUE_KEY = "ndm:analysis:queue"
QUEUE_TTL_SECONDS = 3600
QUEUE_WAIT_INTERVAL_SECONDS = 0.5
DEFAULT_QUEUE_TIMEOUT_SECONDS = 300


def _queue_max_size() -> int:
    """Maximum queue length for waiting analysis jobs."""
    configured_value = getattr(settings, "NDM_ANALYSIS_QUEUE_MAX_SIZE", None)
    if configured_value is None:
        return 100

    try:
        value = int(configured_value)
    except (TypeError, ValueError) as exc:
        raise ValueError("NDM_ANALYSIS_QUEUE_MAX_SIZE must be an integer") from exc

    return max(1, value)


def _redis_client():
    """Return the Redis client used by the configured cache backend."""
    return cache.client.get_client()


def _serialize_job(job_id: str, payload: Optional[Dict[str, Any]] = None) -> str:
    return json.dumps(
        {
            "job_id": job_id,
            "payload": payload or {},
            "created_at": time.time(),
        },
        sort_keys=True,
    )


def queue_analysis_job(job_id: str, payload: Optional[Dict[str, Any]] = None) -> bool:
    """Append a job to the Redis FIFO queue if there is capacity."""
    client = _redis_client()
    item = _serialize_job(job_id, payload)

    script = """
    local key = KEYS[1]
    local max_size = tonumber(ARGV[1])
    local item = ARGV[2]
    local ttl = tonumber(ARGV[3])

    if redis.call("LLEN", key) >= max_size then
        return 0
    end

    redis.call("RPUSH", key, item)
    redis.call("EXPIRE", key, ttl)
    return 1
    """

    return bool(
        client.eval(
            script,
            1,
            QUEUE_KEY,
            _queue_max_size(),
            item,
            QUEUE_TTL_SECONDS,
        )
    )


def queue_front_job_id() -> Optional[str]:
    """Return the job id currently at the front of the queue."""
    item = _redis_client().lindex(QUEUE_KEY, 0)
    if item is None:
        return None

    try:
        return json.loads(item).get("job_id")
    except (TypeError, ValueError, json.JSONDecodeError):
        return None


def remove_queued_job(job_id: str) -> bool:
    """Remove one queued job by job id."""
    client = _redis_client()
    items = client.lrange(QUEUE_KEY, 0, -1)

    for item in items:
        try:
            queued = json.loads(item)
        except (TypeError, ValueError, json.JSONDecodeError):
            continue

        if queued.get("job_id") == job_id:
            client.lrem(QUEUE_KEY, 1, item)
            return True

    return False


async def wait_for_analysis_slot(job_id: str, timeout: int = DEFAULT_QUEUE_TIMEOUT_SECONDS):
    """Wait until this job reaches the head of the queue and can claim a slot."""
    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:
        if await sync_to_async(queue_front_job_id)() == job_id:
            slot_lock = await sync_to_async(acquire_analysis_slot)()

            if slot_lock is not None:
                if await sync_to_async(remove_queued_job)(job_id):
                    return slot_lock
                return None

        await asyncio.sleep(QUEUE_WAIT_INTERVAL_SECONDS)

    await sync_to_async(remove_queued_job)(job_id)
    return None


__all__ = [
    "queue_analysis_job",
    "queue_front_job_id",
    "remove_queued_job",
    "wait_for_analysis_slot",
]
