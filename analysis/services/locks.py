import asyncio
import time

from django.core.cache import cache

def package_analysis_lock(key: str):
    lock_key = key

    lock_acquired = cache.add(lock_key, "running", timeout=120)  # Lock expires in 60 seconds

    if lock_acquired:
        return True
    else:
        return False

def package_analysis_unlock(lock_key: str, complete_key: str):
    cache.delete(lock_key)
    cache.add(complete_key, "complete", timeout=120)

def lock_wait(complete_key: str, timeout: int = 180):
    start = time.monotonic()

    while time.monotonic() - start < timeout:
        if cache.get(complete_key):
            return True

        time.sleep(1)

    return False