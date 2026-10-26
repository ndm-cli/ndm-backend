import time
import asyncio
import uuid

from asgiref.sync import sync_to_async
from django.utils import timezone
from redis.exceptions import LockNotOwnedError
from rest_framework.response import Response
from adrf.views import APIView

from analysis.serializers import AnalyzeSerializer
from analysis.services import analyze_package, resolve_package, get_cached_analysis, save_analysis, build_response, \
    package_analysis_lock, lock_wait, package_analysis_unlock, keep_package_analysis_lock_alive, acquire_analysis_slot, \
    keep_analysis_slot_alive, release_analysis_slot, queue_analysis_job, wait_for_analysis_slot, remove_queued_job
from analysis.openapi import ANALYZE_SCHEMA
import logging

logger = logging.getLogger(__name__)

# Create your views here.


@ANALYZE_SCHEMA
class AnalyzeAPIView(APIView):
    """
    The main View of the backend.
    The analysis is organized here.
    """
    async def post(self, request):
        logger.info("Starting analysis for %s@%s", request.data.get("package"), request.data.get("version"))
        serializer = AnalyzeSerializer(data=request.data) # Check the request data with the serializer
        serializer.is_valid(raise_exception=True)

        resolved = await resolve_package( # resolve the package and version using the resolver service
            package=serializer.validated_data["package"],
            version=serializer.validated_data.get("version"),
        )
        package = resolved["package"]
        version = resolved["version"]

        cached = await get_cached_analysis(package=package, version=version) # Check if the package is cached
        if cached:
            return Response(cached)

        lock_key = f"lock:{package}@{version}"
        complete_key = f"{package}@{version}:complete"

        lock = package_analysis_lock(lock_key) # Acquire a lock for the package analysis

        if lock is not None: # If the lock is acquired, run the analysis

            slot_lock = await sync_to_async( # Acquire an analysis slot
                acquire_analysis_slot,
                thread_sensitive=False,
            )()

            if slot_lock is None: # If no analysis slot is available, release the package lock and return a 503 Service Unavailable response
                job_id = str(uuid.uuid4())
                enqueued = await sync_to_async(
                    queue_analysis_job,
                    thread_sensitive=False,
                )(job_id, {"package": package, "version": version, "lock_key": lock_key})

                if not enqueued:
                    try:
                        lock.release()
                    except LockNotOwnedError:
                        pass
                    return Response(
                        {"error": "Analysis queue is full. Please try again later."},
                        status=503,
                    )

                slot_lock = await sync_to_async(
                    wait_for_analysis_slot,
                    thread_sensitive=False,
                )(job_id, timeout=300)

                if slot_lock is None:
                    try:
                        lock.release()
                    except LockNotOwnedError:
                        pass
                    await sync_to_async(remove_queued_job, thread_sensitive=False)(job_id)
                    return Response(
                        {"error": "Analysis queue timed out. Please try again later."},
                        status=504,
                    )

            slot_alive = asyncio.create_task(keep_analysis_slot_alive(slot_lock)) # Keep the analysis slot alive while the analysis is running
            renewal_task = asyncio.create_task(keep_package_analysis_lock_alive(lock)) # Keep the lock alive while the analysis is running

            try:
                start = time.perf_counter()

                analysis_result = await analyze_package( # run analysis
                    package=package,
                    version=version
                )

                duration_ms = round((time.perf_counter() - start) * 1000)

                await save_analysis( # save the analysis result
                    package=package,
                    version=version,
                    result=analysis_result,
                    duration_ms=duration_ms,
                )
            finally:
                renewal_task.cancel() # Cancel the lock renewal task
                slot_alive.cancel() # Cancel the slot renewal task
                try:
                    await renewal_task
                except asyncio.CancelledError:
                    pass
                try:
                    await slot_alive
                except asyncio.CancelledError:
                    pass
                package_analysis_unlock(lock=lock, complete_key=complete_key) # TODO: Watch out, this is triggered even if the analysis fails, which might not be the desired behavior. Consider handling errors and only unlocking on success.
                release_analysis_slot(slot_lock)

        else:
            completed = await lock_wait(
                complete_key=complete_key,
            ) # Wait for the analysis to complete

            if not completed: # If the analysis is not completed within the timeout, return a 504 Gateway Timeout response
                return Response(
                    {
                        "error": "Analysis is taking too long. Please try again later."
                    },
                    status=504,
                )

            analysis_waited = await get_cached_analysis(package=package, version=version)  # Check if the package is cached
            if analysis_waited:
                return Response(analysis_waited)
            else:
                return Response(
                    {
                        "error": "Analysis failed or timed out. Please try again later."
                    },
                    status=500,
                )

        logger.info("Analysis completed for %s@%s in %d ms", request.data.get("package"), request.data.get("version"), duration_ms)
        return Response(
            build_response(
                package=package,
                version=version,
                analysis=analysis_result,
                cached=False,
                created_at=timezone.now(),
                duration_ms=duration_ms,
            )
        )