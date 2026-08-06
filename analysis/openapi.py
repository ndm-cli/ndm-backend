from drf_spectacular.utils import (
    extend_schema,
    OpenApiExample,
    OpenApiResponse,
)
from analysis.serializers import AnalyzeSerializer
ANALYZE_RESPONSE_EXAMPLE = {
                        "package": "requests",
                        "version": "2.32.3",
                        "cached": False,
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


ANALYZE_SCHEMA = extend_schema(
    summary="Analyze a Node.js package",
    description=(
        "Runs a package analysis inside a sandbox.\n\n"
        "If the requested package/version already exists in the cache, "
        "the cached result is returned instead."
    ),
    request=AnalyzeSerializer,
    responses={
        200: OpenApiResponse(
            description="Analysis completed successfully.",
            examples=[
                OpenApiExample(
                    "Success",
                    value=ANALYZE_RESPONSE_EXAMPLE,
                )
            ],
        ),
        400: OpenApiResponse(
            description="Invalid package name or version.",
        ),
    },
)