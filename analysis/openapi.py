from drf_spectacular.utils import (
    extend_schema,
    OpenApiExample,
    OpenApiResponse,
)
from analysis.serializers import AnalyzeSerializer, AnalyzeResponseSerializer
ANALYZE_RESPONSE_EXAMPLE = {
                        "package": "requests",
                        "version": "2.32.3",
                        "cached": True,
                        "created_at": "2026-08-05T16:30:14Z",
                        "duration_ms": 183,
                        "analysis": {
                            "status": "success",
                            "scores": {
                                "overall": 18,
                                "filesystem": 20,
                                "network": 30,
                                "processes": 50,
                                "secrets": 0,
                            },
                            "summary": {
                                "risk": "low",
                                "recommendation": "Safe to use",
                            },
                            "timeline": [],
                            "details": {},
                        },
}

ANALYZE_RESPONSE_EXAMPLE_PACKAGE_NOT_FOUND = {
    "package": "Package does not exist."
}

ANALYZE_RESPONSE_EXAMPLE_VERSION_NOT_FOUND = {
    "version": f"Version X does not exist."
}

ANALYZE_RESPONSE_ANALYSIS_STARTED = {
    "job_id": "1234567890abcdef",
    "status": "started",
}

ANALYZE_SCHEMA = extend_schema(
    summary="Start a package analysis / Get cached result",
    description=(
        "Starts a package analysis inside a sandbox in a background task.\n\n"
        "If the requested package/version already exists in the cache, "
        "the cached result is returned instead."
    ),
    request=AnalyzeSerializer,
    responses={
        200: OpenApiResponse(
            response=AnalyzeResponseSerializer,
            description="Analysis completed successfully.",
            examples=[
                OpenApiExample(
                    "Success",
                    value=ANALYZE_RESPONSE_EXAMPLE,
                )
            ],
        ),
        202: OpenApiResponse(
            response=AnalyzeResponseSerializer,
            description="Analysis started, but not yet completed.",
            examples=[
                OpenApiExample(
                    "Analysis started",
                    value=ANALYZE_RESPONSE_ANALYSIS_STARTED,
                )
            ],
        ),
        400: OpenApiResponse(
            response=AnalyzeResponseSerializer,
            description="Invalid package name or version.",
            examples=[
                OpenApiExample(
                    "Invalid package",
                    value=ANALYZE_RESPONSE_EXAMPLE_PACKAGE_NOT_FOUND,
                ),
                OpenApiExample(
                    "Invalid version",
                    value=ANALYZE_RESPONSE_EXAMPLE_VERSION_NOT_FOUND,
                )
            ]
        ),
    },
)