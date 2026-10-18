import time
import asyncio
from django.utils import timezone
from rest_framework.response import Response
from adrf.views import APIView

from analysis.serializers import AnalyzeSerializer
from analysis.services import analyze_package, resolve_package, get_cached_analysis, save_analysis, build_response, \
    package_analysis_lock, lock_wait, package_analysis_unlock, keep_package_analysis_lock_alive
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
            renewal_task = asyncio.create_task(keep_package_analysis_lock_alive(lock)) # Keep the lock alive while the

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
                try:
                    await renewal_task
                except asyncio.CancelledError:
                    pass
                package_analysis_unlock(lock=lock, complete_key=complete_key)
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