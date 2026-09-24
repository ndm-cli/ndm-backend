import time
import asyncio
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from analysis.serializers import AnalyzeSerializer
from analysis.services import analyze_package, resolve_package, get_cached_analysis, save_analysis, build_response
from analysis.openapi import ANALYZE_SCHEMA

# Create your views here.


@ANALYZE_SCHEMA
class AnalyzeAPIView(APIView):
    """
    The main View of the backend.
    The analysis is organized here.
    """
    def post(self, request):
        serializer = AnalyzeSerializer(data=request.data) # Check the request data with the serializer
        serializer.is_valid(raise_exception=True)

        resolved = resolve_package( # resolve the package and version using the resolver service
            package=serializer.validated_data["package"],
            version=serializer.validated_data.get("version"),
        )
        package = resolved["package"]
        version = resolved["version"]
        code = 'console.log("Hello from JavaScript!");'

        cached = get_cached_analysis(package=package, version=version) # Check if the package is cached
        if cached:
            return Response(cached)

        start = time.perf_counter()

        analysis_result = asyncio.run(analyze_package( # run analysis
            package=package,
            version=version,
            code=code
        ))

        duration_ms = round((time.perf_counter() - start) * 1000)

        save_analysis( # save the analysis result
            package=package,
            version=version,
            result=analysis_result,
            duration_ms=duration_ms,
        )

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