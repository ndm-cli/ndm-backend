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
    package_analysis_lock, lock_wait, package_analysis_unlock, keep_package_analysis_lock_alive, \
    keep_analysis_slot_alive, release_analysis_slot, wait_for_analysis_slot, remove_queued_job, \
    try_claim_slot_or_enqueue, store_job_status, store_job_result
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
        if cached: #if cached, return the cached result
            return Response(cached)

        lock_key = f"lock:{package}@{version}"
        complete_key = f"{package}@{version}:complete"
        job_id = str(uuid.uuid4())  # Generate a unique job ID for the analysis

        lock = package_analysis_lock(lock_key) # Acquire a lock for the package analysis

        if lock is not None: # If the lock is acquired, run the analysis

            renewal_task = asyncio.create_task(keep_package_analysis_lock_alive(lock))

            try:
                decision = await sync_to_async( # Check if the analysis can be run immediately or needs to be queued
                    try_claim_slot_or_enqueue,
                    thread_sensitive=False,
                )(
                    job_id,
                    {"package": package, "version": version, "lock_key": lock_key},
                )
                store_job_status(job_id, decision["status"]) # Store the job status in Redis

                if decision["status"] == "queue_full": # If the analysis queue is full, unlock and return a 503 Service Unavailable response
                    package_analysis_unlock(
                        lock=lock,
                        complete_key=complete_key,
                    )
                    store_job_result(job_id, {"error": "Analysis queue is full. Please try again later."}) # Store the job result in Redis
                    return Response(
                        {"error": "Analysis queue is full. Please try again later."},
                        status=503,
                    )

                if decision["status"] == "queued": # If the analysis is queued, wait for a slot to become available
                    slot_lock = await wait_for_analysis_slot(job_id, timeout=300)
                    if slot_lock is None: # if the analysis queue times out, unlock and return a 504 Gateway Timeout response
                        package_analysis_unlock(
                            lock=lock,
                            complete_key=complete_key,
                        )
                        store_job_result(job_id, {"error": "Analysis queue timed out. Please try again later."}) # Store the job result in Redis
                        store_job_status(job_id, "timeout") # Store the job status as timeout in Redis
                        return Response(
                            {"error": "Analysis queue timed out. Please try again later."},
                            status=504,
                        )
                else: # If the analysis can be run immediately, acquire the slot lock from the decision
                    slot_lock = decision["slot_lock"]

                slot_alive = asyncio.create_task(keep_analysis_slot_alive(slot_lock)) # Keep the analysis slot alive while the analysis is running

                try:
                    store_job_status(job_id, "running") # Store the job status as running in Redis
                    start = time.perf_counter() # Start the timer for the analysis duration

                    analysis_result = await analyze_package( # run analysis
                        package=package,
                        version=version
                    )

                    duration_ms = round((time.perf_counter() - start) * 1000) # Calculate the duration of the analysis in milliseconds

                    await save_analysis( # save the analysis result
                        package=package,
                        version=version,
                        result=analysis_result,
                        duration_ms=duration_ms,
                    )
                except Exception as e:
                    store_job_result(job_id, {"error": "Analysis failed. Please try again later."}) # Store the job result in Redis
                    logger.error("Analysis failed for %s@%s: %s", package, version, str(e))
                    store_job_status(job_id, "failed") # Store the job status as failed in Redis
                    return Response(
                        {"error": "Analysis failed. Please try again later."},
                        status=500,
                    )
                finally:
                    slot_alive.cancel() # Cancel the slot renewal task
                    try:
                        await slot_alive
                    except asyncio.CancelledError:
                        pass
                    package_analysis_unlock(lock=lock, complete_key=complete_key) # TODO: Watch out, this is triggered even if the analysis fails, which might not be the desired behavior. Consider handling errors and only unlocking on success.
                    release_analysis_slot(slot_lock) # Release the analysis slot lock
            finally:
                renewal_task.cancel() # Cancel the lock renewal task
                try:
                    await renewal_task
                except asyncio.CancelledError:
                    pass

        else:
            store_job_status(job_id, "waiting_for_completion") # Store the job status as waiting in Redis
            completed = await lock_wait(
                complete_key=complete_key,
            ) # Wait for the analysis to complete

            if not completed: # If the analysis is not completed within the timeout, return a 504 Gateway Timeout response
                store_job_status(job_id, "timeout") # Store the job status as timeout in Redis
                store_job_result(job_id, {"error": "Analysis is taking too long. Please try again later."}) # Store the job result in Redis
                return Response(
                    {
                        "error": "Analysis is taking too long. Please try again later."
                    },
                    status=504,
                )

            analysis_waited = await get_cached_analysis(package=package, version=version)  # Check if the package is cached
            if analysis_waited:
                store_job_status(job_id, "complete") # Store the job status as complete in Redis
                store_job_result(job_id, analysis_waited) # Store the job result in Redis
                return Response(analysis_waited) # Return the cached result if the analysis is completed and cached
            else:
                store_job_result(job_id, {"error": "Analysis failed or timed out. Please try again later."}) # Store the job result in Redis
                store_job_status(job_id, "failed_to_complete") # Store the job status as failed in Redis
                return Response(
                    {
                        "error": "Analysis failed or timed out. Please try again later."
                    },
                    status=500,
                )

        logger.info("Analysis completed for %s@%s in %d ms", request.data.get("package"), request.data.get("version"), duration_ms)
        store_job_result(job_id, build_response(
            package=package,
            version=version,
            analysis=analysis_result,
            cached=False,
            created_at=timezone.now(),
            duration_ms=duration_ms,
        )) # Store the job result in Redis
        store_job_status(job_id, "complete") # Store the job status as complete in Redis
        return Response( # Return the analysis result (not cached, as it was just computed)
            build_response(
                package=package,
                version=version,
                analysis=analysis_result,
                cached=False,
                created_at=timezone.now(),
                duration_ms=duration_ms,
            )
        )