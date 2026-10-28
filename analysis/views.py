import time
import asyncio
import uuid
import logging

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
from analysis.job import process_analysis_job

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

        return await process_analysis_job(
            job_id=job_id,
            package=package,
            version=version,
            lock_key=lock_key,
            complete_key=complete_key,
        )