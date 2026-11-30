import asyncio
import logging
import uuid

from adrf.views import APIView
from rest_framework.response import Response

from analysis.job import process_analysis_job
from analysis.openapi import ANALYZE_SCHEMA
from analysis.serializers import AnalyzeSerializer
from analysis.services import get_cached_analysis, resolve_package

logger = logging.getLogger(__name__)

# Create your views here.


@ANALYZE_SCHEMA
class AnalyzeAPIView(APIView):
    """
    The main View of the backend.
    The analysis is organized here.
    """

    async def post(self, request):
        serializer = AnalyzeSerializer(data=request.data)  # Check the request data with the serializer
        serializer.is_valid(raise_exception=True)

        resolved = await resolve_package(  # resolve the package and version using the resolver service
            package=serializer.validated_data["package"],
            version=serializer.validated_data.get("version"),
        )
        package = resolved["package"]
        version = resolved["version"]

        cached = await get_cached_analysis(package=package, version=version)  # Check if the package is cached
        if cached:  # if cached, return the cached result
            return Response(cached)

        lock_key = f"lock:{package}@{version}"
        complete_key = f"{package}@{version}:complete"
        job_id = str(uuid.uuid4())  # Generate a unique job ID for the analysis

        # Create a task to process the analysis job in the background
        logger.info("Analysis requested for %s@%s", request.data.get("package"), request.data.get("version"))
        asyncio.create_task(
            process_analysis_job(
                job_id=job_id,
                package=package,
                version=version,
                lock_key=lock_key,
                complete_key=complete_key,
            )
        )

        return Response(  # Return a response indicating that the analysis has started
            {"job_id": job_id, "status": "started"},
            status=202,
        )
