from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiResponse,
    extend_schema,
)

UPTIME_RESPONSE_EXAMPLE = {
  "monitor": {
    "id": 1,
    "name": "NDM API",
    "url": "https://api.ndm-cli.dev/health/"
  },
  "current": {
    "is_up": True,
    "status": "operational",
    "response_time_ms": 84,
    "status_code": 200,
    "checked_at": "2026-09-28T13:00:00Z"
  },
  "uptime": {
    "period_days": 90,
    "percentage": 99.97,
    "days": [
      {
        "date": "2026-09-28",
        "status": "operational",
        "percentage": 100.0,
        "checks_total": 288,
        "checks_up": 288
      },
      {
        "date": "2026-09-27",
        "status": "degraded",
        "percentage": 99.65,
        "checks_total": 288,
        "checks_up": 287
      },
      {
        "date": "2026-09-26",
        "status": "no_data",
        "percentage": None,
        "checks_total": 0,
        "checks_up": 0
      },
      {
        "date": "2026-09-25",
        "status": "partial_outage",
        "percentage": 100.0,
        "checks_total": 288,
        "checks_up": 150
      },
      {
        "date": "2026-09-24",
        "status": "major_outage",
        "percentage": 100.0,
        "checks_total": 288,
        "checks_up": 100
      }
    ]
  }
}

UPTIME_SCHEMA = extend_schema(
    summary="Get uptime information for all enabled monitors",
    description=(
        "Returns the current status and uptime percentage for all enabled monitors.\n\n"
        "The response includes the current status, response time, and status code for each monitor, "
        "as well as the uptime percentage over the last 90 days."
    ),
    responses={
        200: OpenApiResponse(
            response=UPTIME_RESPONSE_EXAMPLE,
            description="Uptime information retrieved successfully.",
            examples=[
                OpenApiExample(
                    "Success",
                    value=UPTIME_RESPONSE_EXAMPLE,
                )
            ],
        ),
        500: OpenApiResponse(
            description="Internal server error.",
        ),
    },
)