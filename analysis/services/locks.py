import asyncio
from contextlib import asynccontextmanager


_locks: dict[str, asyncio.Lock] = {}
_lock_users: dict[str, int] = {}
_registry_lock = asyncio.Lock()


@asynccontextmanager
async def package_analysis_lock(key: str):
    # Get or create the lock and register this caller.
    async with _registry_lock:
        lock = _locks.get(key)

        if lock is None:
            lock = asyncio.Lock()
            _locks[key] = lock

        _lock_users[key] = _lock_users.get(key, 0) + 1

    try:
        # Only one caller per key can enter this section at a time.
        async with lock:
            yield
    finally:
        # Remove unused locks to avoid unbounded dictionary growth.
        async with _registry_lock:
            _lock_users[key] -= 1

            if _lock_users[key] == 0:
                del _lock_users[key]
                del _locks[key]