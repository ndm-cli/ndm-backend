import asyncio
import time

from asgiref.sync import sync_to_async
from django.core.cache import cache
from django.conf import settings
from redis.exceptions import LockNotOwnedError, RedisError

LOCK_WAITERS_KEY = "ndm:analysis:lock_waiters"
LOCK_WAITERS_TTL = 300
DEFAULT_MAX_LOCK_WAITERS = 100
LOCK_TTL = 120
LOCK_RENEW_INTERVAL = 30
COMPLETION_TTL = 120


def package_analysis_lock(key: str):
    """Acquire a Redis lock without waiting."""

    lock = cache.lock(
        key,
        timeout=LOCK_TTL,
        thread_local=False,
    )

    if lock.acquire(blocking=False):
        return lock

    return None


async def keep_package_analysis_lock_alive(lock) -> None:
    """Renew the lock periodically while analysis is running."""

    while True:
        await asyncio.sleep(LOCK_RENEW_INTERVAL)

        try:
            await sync_to_async(
                lock.extend,
                thread_sensitive=False,
            )(LOCK_TTL, replace_ttl=True)

        except LockNotOwnedError:
            # The lock expired or is no longer owned by this task.
            return


def package_analysis_unlock(lock, complete_key: str) -> None:
    """Signal completion and release the lock."""

    cache.set(
        complete_key,
        "complete",
        timeout=COMPLETION_TTL,
    )

    try:
        lock.release()
    except LockNotOwnedError:
        # The lock is no longer owned by this task.
        pass


def _max_lock_waiters() -> int:
    """Maximum number of tasks allowed to wait for another job's package lock at once."""
    configured_value = getattr(
        settings,
        "NDM_ANALYSIS_MAX_LOCK_WAITERS",
        getattr(settings, "NDM_ANALYSIS_QUEUE_MAX_SIZE", DEFAULT_MAX_LOCK_WAITERS),
    )

    try:
        value = int(configured_value)
    except (TypeError, ValueError):
        return DEFAULT_MAX_LOCK_WAITERS

    return max(1, value)


def acquire_lock_waiter_slot() -> bool:
    """Atomically reserve a slot for a task that must wait on another job's lock.

    Returns False when the global waiter limit is reached, in which case the caller must
    not wait. The counter is stored in Redis so the limit holds across worker processes
    and carries a TTL so that leaked slots from crashed workers expire on their own.
    """
    script = """
    local current = redis.call("INCR", KEYS[1])
    if current > tonumber(ARGV[1]) then
        redis.call("DECR", KEYS[1])
        return 0
    end
    redis.call("EXPIRE", KEYS[1], tonumber(ARGV[2]))
    return 1
    """

    client = cache.client.get_client()
    return bool(
        client.eval(
            script,
            1,
            LOCK_WAITERS_KEY,
            _max_lock_waiters(),
            LOCK_WAITERS_TTL,
        )
    )


def release_lock_waiter_slot() -> None:
    """Release a slot previously reserved with acquire_lock_waiter_slot (never below zero)."""
    script = """
    local current = tonumber(redis.call("GET", KEYS[1]) or "0")
    if current > 0 then
        redis.call("DECR", KEYS[1])
    end
    return 1
    """

    try:
        cache.client.get_client().eval(script, 1, LOCK_WAITERS_KEY)
    except RedisError:
        # The counter has a TTL, so a slot that cannot be released now will expire.
        pass


async def lock_wait(
    complete_key: str,
    timeout: int = 180,
) -> bool:
    """Wait asynchronously for another request to finish."""

    start = time.monotonic()

    while time.monotonic() - start < timeout:
        completed = await sync_to_async(
            cache.get,
            thread_sensitive=False,
        )(complete_key)

        if completed:
            return True

        await asyncio.sleep(1)

    return False
