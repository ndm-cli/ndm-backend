from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiResponse,
    extend_schema,
)

from analysis.serializers import AnalyzeResponseSerializer, AnalyzeSerializer, AnalyzeResponseStartedSerializer, AnalyzeResponseErrorSerializer

ANALYZE_RESPONSE_EXAMPLE = {
  "package": "ms",
  "version": "2.1.3",
  "cached": True,

  "analysis": {
    "errors": "",
    "status": "success",
    "metrics": {
      "network": {
        "unique_ips": 26,
        "unique_ports": 3,
        "connect_events": 120,
        "unique_targets": 29
      },
      "process": {
        "fork_events": 32,
        "clone_events": 59,
        "execve_events": 44,
        "executed_processes": 15
      },
      "data_access": {
        "read_files": 606,
        "opened_files": 2015,
        "unique_files": 2021,
        "written_files": 17,
        "file_extensions": {
          ".js": 564,
          ".md": 2,
          ".cjs": 2,
          ".log": 2,
          ".conf": 4,
          ".json": 265
        }
      },
      "data_quality": {
        "total_events": 16150,
        "dropped_events": 0,
        "malformed_events": 0
      }
    },
    "implementation": "still in development"
  },

  "created_at": "2026-11-22T16:03:14.066257+00:00",
  "duration_ms": 12340
}

ANALYZE_RESPONSE_EXAMPLE_PACKAGE_NOT_FOUND = {"package": "Package does not exist."}

ANALYZE_RESPONSE_EXAMPLE_VERSION_NOT_FOUND = {"version": "Version X does not exist."}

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
            description="Analysis cached result returned successfully.",
            examples=[
                OpenApiExample(
                    "Success",
                    value=ANALYZE_RESPONSE_EXAMPLE,
                )
            ],
        ),
        202: OpenApiResponse(
            response=AnalyzeResponseStartedSerializer,
            description="Analysis started, but not yet completed.",
            examples=[
                OpenApiExample(
                    "Analysis started",
                    value=ANALYZE_RESPONSE_ANALYSIS_STARTED,
                )
            ],
        ),
        400: OpenApiResponse(
            response=AnalyzeResponseErrorSerializer,
            description="Invalid package name or version.",
            examples=[
                OpenApiExample(
                    "Invalid package",
                    value=ANALYZE_RESPONSE_EXAMPLE_PACKAGE_NOT_FOUND,
                ),
                OpenApiExample(
                    "Invalid version",
                    value=ANALYZE_RESPONSE_EXAMPLE_VERSION_NOT_FOUND,
                ),
            ],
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
                                "example": (
                                    "event: status\n"
                                    'data: {"job_id": "12345", "status": {"status":"queued"}}\n\n'
                                    "event: status\n"
                                    'data: {"job_id": "12345", "status": {"status":"direct"}}\n\n'
                                    "event: status\n"
                                    'data: {"job_id": "12345", "status": {"status": "running"}}\n\n'
                                    "event: completed\n"
                                    'data: {"job_id": "12345", "status": {"status": "complete"}, "result": {...}}\n\n'
                                ),
                            },
                            "examples": {
                                "queued": {
                                    "summary": "Job queued",
                                    "value": (
                                        'event: status\n'
                                        'data: {"job_id": "12345", "status": {"status":"queued"}}\n\n'
                                    ),
                                },
                                "direct": {
                                    "summary": "Job started directly",
                                    "value": (
                                        'event: status\n'
                                        'data: {"job_id": "12345", "status": {"status":"direct"}}\n\n'
                                    ),
                                },
                                "running": {
                                    "summary": "Job running",
                                    "value": (
                                        'event: status\n'
                                        'data: {"job_id": "12345", "status": {"status": "running"}}\n\n'
                                    ),
                                },
                                "waiting_for_completion": {
                                    "summary": "Job waiting for completion (another instance is running)",
                                    "value": (
                                        'event: status\n'
                                        'data: {"job_id": "12345", "status": {"status": "waiting_for_completion"}}\n\n'
                                    ),
                                },
                                "completed": {
                                    "summary": "Job completed",
                                    "value": (
                                        'event: completed\n'
                                        'data: {"job_id": "12345", "status": {"status": "complete"}, "result": {...}}\n\n'
                                    ),
                                },
                                "failed": {
                                    "summary": "Job failed",
                                    "value": (
                                        'event: completed\n'
                                        'data: {"job_id": "12345", "status": {"status": "failed"}, "result": {...}}\n\n'
                                    ),
                                },
                                "failed_to_complete": {
                                    "summary": "Job failed to complete",
                                    "value": (
                                        'event: completed\n'
                                        'data: {"job_id": "12345", "status": {"status": "failed_to_complete"}, "result": {...}}\n\n'
                                    ),
                                },
                                "timeout": {
                                    "summary": "Job timed out",
                                    "value": (
                                        'event: completed\n'
                                        'data: {"job_id": "12345", "status": {"status": "timeout"}, "result": {...}}\n\n'
                                    ),
                                },
                                "queue_full": {
                                    "summary": "Job queue full",
                                    "value": (
                                        'event: completed\n'
                                        'data: {"job_id": "12345", "status": {"status": "queue_full"}, "result": {...}}\n\n'
                                    ),
                                },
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
