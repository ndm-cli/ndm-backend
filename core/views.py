import os
import requests
from django.shortcuts import render
from django.db import connections
from django.db.utils import OperationalError
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from drf_spectacular.utils import (
    extend_schema,
    OpenApiResponse,
    OpenApiExample,
)

from core.serializers import HealthCheckResponseSerializer

# Helper Functions
def check_postgres():
    try:
        connection = connections['default']
        connection.cursor()  # versucht DB-Verbindung aufzubauen
        return "healthy"
    except OperationalError:
        return "unhealthy"


def check_opensandbox():
    try:
        api_key = os.environ["OPENSANDBOX_SERVER_API_KEY"]
        resp = requests.get(
            "http://opendsandbox:8090/health",
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=2,
        )
        return "healthy" if resp.status_code == 200 else "unhealthy"
    except Exception:
        return "unhealthy"

# Create your views here.


@extend_schema(
    summary="Health check",
    description="Returns the current backend, postgres and opensandbox status.",
    responses={
        200: OpenApiResponse(
            response=HealthCheckResponseSerializer,
            description="Backend is healthy.",
            examples=[
                OpenApiExample(
                    "Healthy",
                    value={
                        "service": "ndm-backend",
                        "backend": "ok",
                        "postgres": "healthy",
                        "opendsandbox": "healthy",
                    },
                ),
                OpenApiExample(
                    "Opensandbox Unhealthy",
                    value={
                        "service": "ndm-backend",
                        "backend": "ok",
                        "postgres": "healthy",
                        "opendsandbox": "unhealthy",
                    },
                ),
                OpenApiExample(
                    "Postgres Unhealthy",
                    value={
                        "service": "ndm-backend",
                        "backend": "ok",
                        "postgres": "unhealthy",
                        "opendsandbox": "healthy",
                    },
                )
            ],
        ),
        404: OpenApiResponse(
            response=HealthCheckResponseSerializer,
            description="Backend is unhealthy. (offline or misconfigured)",
            examples=[
                OpenApiExample(
                    "Unhealthy",
                    value={
                        "status": "404 Not Found",
                    },
                )
            ],
        ),
    },
)
class HealthCheckView(APIView):
    def get(self, request):
        postgres_status = check_postgres()
        opendsandbox_status = check_opensandbox()

        return Response(
            {
                "service": "ndm-backend",
                "backend": "ok",
                "postgres": postgres_status,
                "opendsandbox": opendsandbox_status,
            },
            status=status.HTTP_200_OK,
        )

class UptimeView(APIView):
    """
    Returns the uptime of the backend.
    """

    def get(self, request):
        return render(request, "uptime.html")
