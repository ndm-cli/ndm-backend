import asyncio
import json
import time
from typing import Any, Dict, Optional

from django.conf import settings
from django.core.cache import cache
from redis.exceptions import RedisError

from analysis.services.limit_checker import acquire_analysis_slot, release_analysis_slot


QUEUE_KEY = "ndm:analysis:queue"
QUEUE_TTL_SECONDS = 3600
QUEUE_WAIT_INTERVAL_SECONDS = 0.5
DEFAULT_QUEUE_TIMEOUT_SECONDS = 300
QUEUE_RESERVATION_TTL_SECONDS = 30
QUEUE_GUARD_KEY = "ndm:analysis:queue:gate"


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


def _reservation_key(job_id: str) -> str:
    return f"ndm:analysis:queue:reservation:{job_id}"

def _serialize_job(job_id: str, payload: Optional[Dict[str, Any]] = None) -> str:
    return json.dumps(
        {
            "job_id": job_id,
            "payload": payload or {},
            "created_at": time.time(),
        },
        sort_keys=True,
    )


def _queue_job_payload(job_id: str) -> Optional[str]:
    """Return the serialized payload for a queued job if it is still reserved."""
    client = _redis_client()
    value = client.get(_reservation_key(job_id))
    if value is None:
        return None
    return value.decode("utf-8") if isinstance(value, bytes) else str(value)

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


def reserve_queue_head(job_id: str) -> bool:
    """Atomically pop the queue head if it still belongs to this job and mark it as reserved."""
    client = _redis_client()
    script = """
    local queue_key = KEYS[1]
    local reservation_key = KEYS[2]
    local expected_job_id = ARGV[1]
    local ttl = tonumber(ARGV[2])

    local head = redis.call("LINDEX", queue_key, 0)
    if not head then
        return 0
    end

    local ok, payload = pcall(cjson.decode, head)
    if not ok or type(payload) ~= "table" then
        return 0
    end

    if payload.job_id ~= expected_job_id then
        return 0
    end

    redis.call("LPOP", queue_key)
    redis.call("SET", reservation_key, head, "EX", ttl, "NX")
    return 1
    """

    return bool(
        client.eval(
            script,
            2,
            QUEUE_KEY,
            _reservation_key(job_id),
            job_id,
            QUEUE_RESERVATION_TTL_SECONDS,
        )
    )


def requeue_reserved_job(job_id: str) -> bool:
    """Reinsert a reserved waiting job back into the front of the queue for retry."""
    client = _redis_client()
    payload = _queue_job_payload(job_id)
    if payload is None:
        return False

    client.lpush(QUEUE_KEY, payload)
    client.delete(_reservation_key(job_id))
    return True


def clear_queue_reservation(job_id: str) -> None:
    """Remove the queue reservation for a job once it has successfully claimed a slot."""
    _redis_client().delete(_reservation_key(job_id))


def queue_front_job_id() -> Optional[str]:
    """Return the job id currently at the front of the queue."""
    item = _redis_client().lindex(QUEUE_KEY, 0)
    if item is None:
        return None

    try:
        return json.loads(item).get("job_id")
    except (TypeError, ValueError, json.JSONDecodeError):
        return None


def queue_length() -> int:
    """Return the current number of queued jobs."""
    try:
        return int(_redis_client().llen(QUEUE_KEY))
    except RedisError:
        return 0


def queue_has_pending_jobs() -> bool:
    """Return True when there are still queued jobs waiting ahead of this request."""
    try:
        return queue_length() > 0
    except RedisError:
        return False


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
            clear_queue_reservation(job_id)
            return True

    clear_queue_reservation(job_id)
    return False


async def wait_for_analysis_slot(job_id: str, timeout: int = DEFAULT_QUEUE_TIMEOUT_SECONDS):
    """Wait until this job reaches the head of the queue and can claim a slot.

    The polling itself stays asynchronous and only performs short Redis/slot checks in
    worker threads, so a queued request no longer blocks an ASGI executor for minutes.
    """
    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:
        front_job_id = await asyncio.to_thread(queue_front_job_id)
        if front_job_id == job_id:
            if not await asyncio.to_thread(reserve_queue_head, job_id):
                await asyncio.sleep(QUEUE_WAIT_INTERVAL_SECONDS)
                continue

            slot_lock = await asyncio.to_thread(acquire_analysis_slot)
            if slot_lock is None:
                await asyncio.to_thread(requeue_reserved_job, job_id)
                await asyncio.sleep(QUEUE_WAIT_INTERVAL_SECONDS)
                continue

            await asyncio.to_thread(clear_queue_reservation, job_id)
            return slot_lock

        await asyncio.sleep(QUEUE_WAIT_INTERVAL_SECONDS)

    await asyncio.to_thread(_cleanup_waiting_job, job_id)
    return None


def _cleanup_waiting_job(job_id: str) -> None:
    """Recover a stale queued job if timed out or if the worker died after reserving it."""
    if _queue_job_payload(job_id) is not None:
        requeue_reserved_job(job_id)
        return

    remove_queued_job(job_id)


def try_claim_slot_or_enqueue(job_id: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Serialize queue-state checks and direct slot acquisition to avoid overtaking queued work.

    If Redis is temporarily unavailable, we fall back to direct slot acquisition instead of
    crashing the request path. This preserves legacy behavior for tests and degraded envs,
    while still protecting the ordered queue path when Redis is healthy.
    """
    queue_guard = cache.lock(QUEUE_GUARD_KEY, timeout=15, thread_local=False)
    with queue_guard:
        try:
            if queue_length() > 0:
                if queue_analysis_job(job_id, payload):
                    return {"status": "queued", "job_id": job_id, "slot_lock": None}
                return {"status": "queue_full", "job_id": job_id, "slot_lock": None}
        except RedisError:
            pass

        slot_lock = acquire_analysis_slot()
        if slot_lock is not None:
            return {"status": "direct", "job_id": job_id, "slot_lock": slot_lock}

        try:
            if queue_analysis_job(job_id, payload):
                return {"status": "queued", "job_id": job_id, "slot_lock": None}
        except RedisError:
            return {"status": "queue_full", "job_id": job_id, "slot_lock": None}

        return {"status": "queue_full", "job_id": job_id, "slot_lock": None}


__all__ = [
    "queue_analysis_job",
    "queue_front_job_id",
    "queue_length",
    "queue_has_pending_jobs",
    "remove_queued_job",
    "reserve_queue_head",
    "requeue_reserved_job",
    "clear_queue_reservation",
    "wait_for_analysis_slot",
    "try_claim_slot_or_enqueue",
]
