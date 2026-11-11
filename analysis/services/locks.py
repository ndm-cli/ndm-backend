import asyncio
import time

from asgiref.sync import sync_to_async
from django.core.cache import cache
from redis.exceptions import LockNotOwnedError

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
