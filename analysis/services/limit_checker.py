import asyncio

from asgiref.sync import sync_to_async
from django.core.cache import cache
from django.conf import settings

from redis.exceptions import LockNotOwnedError


LOCK_TTL = 120
LOCK_RENEW_INTERVAL = 30
COMPLETION_TTL = 120


def acquire_analysis_slot():
    """Acquire any available analysis slot without waiting."""
    max_slots = settings.NDM_MAX_CONCURRENT_ANALYSES

    for slot_id in range(max_slots):
        lock = cache.lock(
            f"ndm:analysis:slot:{slot_id}",
            timeout=LOCK_TTL,
            thread_local=False,
        )

        if lock.acquire(blocking=False):
            return lock

    return None


async def keep_analysis_slot_alive(lock) -> None:
    """Renew the slot lock periodically while analysis is running."""
    while True:
        await asyncio.sleep(LOCK_RENEW_INTERVAL)

        try:
            await sync_to_async(
                lock.extend,
                thread_sensitive=False,
            )(LOCK_TTL, replace_ttl=True)

        except LockNotOwnedError:
            return


def release_analysis_slot(lock) -> None:
    """Release the reserved analysis slot."""
    try:
        lock.release()
    except LockNotOwnedError:
        pass
