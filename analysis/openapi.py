from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiResponse,
    extend_schema,
)

from analysis.serializers import AnalyzeResponseSerializer, AnalyzeSerializer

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
    "version": "Version X does not exist."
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

ANALYSIS_OPENAPI_PATHS = {
    "/api/v1/status/{job_id}/": {
        "get": {
            "operationId": "analysis_status_retrieve",
            "summary": "Get the status of a job",
            "description": (
                "Retrieves the status of an analysis job "
                "using Server-Sent Events (SSE). "
                "The stream sends status updates and a "
                "completed event when the job finishes."
            ),
            "parameters": [
                {
                    "name": "job_id",
                    "in": "path",
                    "required": True,
                    "description": "UUID of the analysis job.",
                    "schema": {
                        "type": "string",
                        "format": "uuid",
                    },
                },
            ],
            "responses": {
                "200": {
                    "description": "SSE stream with job status updates.",
                    "content": {
                        "text/event-stream": {
                            "schema": {
                                "type": "string",
                            },
                        },
                    },
                },
                "404": {
                    "description": "Job not found.",
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "error": {
                                        "type": "string",
                                    },
                                },
                            },
                        },
                    },
                },
            },
        },
    },
}