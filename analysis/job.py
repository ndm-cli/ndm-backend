import asyncio
import logging
import time

from asgiref.sync import sync_to_async
from django.utils import timezone

from analysis.services import (
    analyze_package,
    build_response,
    get_cached_analysis,
    keep_analysis_slot_alive,
    keep_package_analysis_lock_alive,
    lock_wait,
    package_analysis_lock,
    package_analysis_unlock,
    release_analysis_slot,
    save_analysis,
    store_job_result,
    store_job_status,
    try_claim_slot_or_enqueue,
    wait_for_analysis_slot,
)
from analysis.services.locks import acquire_lock_waiter_slot, release_lock_waiter_slot

logger = logging.getLogger(__name__)


async def process_analysis_job(job_id: str, package: str, version: str, lock_key: str, complete_key: str) -> None:
    """
    Process an analysis job for a given package and version.
    This function handles the entire lifecycle of the analysis job, including acquiring locks,
    checking for cached results, running the analysis, and storing the results.

    Args:
        job_id (str): Unique identifier for the analysis job.
        package (str): The name of the package to analyze.
        version (str): The version of the package to analyze.
        lock_key (str): The key used for acquiring the lock.
        complete_key (str): The key used to signal completion of the analysis.
    """
    try:
        lock = package_analysis_lock(lock_key)  # Acquire a lock for the package analysis

        if lock is not None:  # If the lock is acquired, run the analysis
            cached_analysis = await get_cached_analysis(package=package, version=version)
            if cached_analysis is not None:
                package_analysis_unlock(lock=lock, complete_key=complete_key)
                store_job_result(job_id, cached_analysis)
                store_job_status(job_id, "complete")
                return

            renewal_task = asyncio.create_task(keep_package_analysis_lock_alive(lock))

            try:
                decision = await sync_to_async(  # Check if the analysis can be run immediately or needs to be queued
                    try_claim_slot_or_enqueue,
                    thread_sensitive=False,
                )(
                    job_id,
                    {"package": package, "version": version, "lock_key": lock_key},
                )
                store_job_status(job_id, decision["status"])  # Store the job status in Redis

                if (
                    decision["status"] == "queue_full"
                ):  # If the analysis queue is full, unlock and return a 503 Service Unavailable response
                    package_analysis_unlock(
                        lock=lock,
                        complete_key=complete_key,
                    )
                    store_job_result(
                        job_id, {"error": "Analysis queue is full. Please try again later."}
                    )  # Store the job result in Redis
                    return

                if decision["status"] == "queued":  # If the analysis is queued, wait for a slot to become available
                    slot_lock = await wait_for_analysis_slot(job_id, timeout=300)
                    if (
                        slot_lock is None
                    ):  # if the analysis queue times out, unlock and return a 504 Gateway Timeout response
                        package_analysis_unlock(
                            lock=lock,
                            complete_key=complete_key,
                        )
                        store_job_result(
                            job_id, {"error": "Analysis queue timed out. Please try again later."}
                        )  # Store the job result in Redis
                        store_job_status(job_id, "timeout")  # Store the job status as timeout in Redis
                        return

                else:  # If the analysis can be run immediately, acquire the slot lock from the decision
                    slot_lock = decision["slot_lock"]

                slot_alive = asyncio.create_task(
                    keep_analysis_slot_alive(slot_lock)
                )  # Keep the analysis slot alive while the analysis is running

                try:
                    store_job_status(job_id, "running")  # Store the job status as running in Redis
                    start = time.perf_counter()  # Start the timer for the analysis duration

                    analysis_result = await analyze_package(  # run analysis
                        package=package, version=version
                    )

                    duration_ms = round(
                        (time.perf_counter() - start) * 1000
                    )  # Calculate the duration of the analysis in milliseconds

                    await save_analysis(  # save the analysis result
                        package=package,
                        version=version,
                        result=analysis_result,
                        duration_ms=duration_ms,
                    )
                except Exception as e:
                    store_job_result(
                        job_id, {"error": "Analysis failed. Please try again later."}
                    )  # Store the job result in Redis
                    store_job_status(job_id, "failed")  # Store the job status as failed in Redis
                    logger.exception("Analysis failed for %s@%s: %s", package, version, str(e))
                    return
                finally:
                    slot_alive.cancel()  # Cancel the slot renewal task
                    try:
                        await slot_alive
                    except asyncio.CancelledError:
                        pass
                    package_analysis_unlock(
                        lock=lock, complete_key=complete_key
                    )  # TODO: Watch out, this is triggered even if the analysis fails, which might not be the desired behavior. Consider handling errors and only unlocking on success.
                    release_analysis_slot(slot_lock)  # Release the analysis slot lock
            finally:
                renewal_task.cancel()  # Cancel the lock renewal task
                try:
                    await renewal_task
                except asyncio.CancelledError:
                    pass

        else:
            # Bound the number of tasks that may poll Redis while waiting for another job's lock.
            waiter_admitted = await sync_to_async(acquire_lock_waiter_slot, thread_sensitive=False)()
            if not waiter_admitted:
                store_job_result(job_id, {"error": "Analysis queue is full. Please try again later."})
                store_job_status(job_id, "queue_full")
                return

            try:
                store_job_status(job_id, "waiting_for_completion")  # Store the job status as waiting in Redis
                completed = await lock_wait(
                    complete_key=complete_key,
                )  # Wait for the analysis to complete
            finally:
                await sync_to_async(release_lock_waiter_slot, thread_sensitive=False)()

            if (
                not completed
            ):  # If the analysis is not completed within the timeout, return a 504 Gateway Timeout response
                store_job_status(job_id, "timeout")  # Store the job status as timeout in Redis
                store_job_result(
                    job_id, {"error": "Analysis is taking too long. Please try again later."}
                )  # Store the job result in Redis
                return

            analysis_waited = await get_cached_analysis(
                package=package, version=version
            )  # Check if the package is cached
            if analysis_waited:
                store_job_status(job_id, "complete")  # Store the job status as complete in Redis
                store_job_result(job_id, analysis_waited)  # Store the job result in Redis
                return
            else:
                store_job_result(
                    job_id, {"error": "Analysis failed or timed out. Please try again later."}
                )  # Store the job result in Redis
                store_job_status(job_id, "failed_to_complete")  # Store the job status as failed in Redis
                return

        store_job_result(
            job_id,
            build_response(
                package=package,
                version=version,
                analysis=analysis_result,
                cached=False,
                created_at=timezone.now(),
                duration_ms=duration_ms,
            ),
        )  # Store the job result in Redis
        store_job_status(job_id, "complete")  # Store the job status as complete in Redis
        return
    except Exception:
        logger.exception("Background job %s crashed", job_id)
        store_job_status(job_id, "failed")  # Store the job status as failed in Redis
        store_job_result(
            job_id, {"error": "An error occurred while processing the job."}
        )  # Store the job result in Redis
