import os
import requests
from django.shortcuts import render
from django.db import connections
from django.db.utils import OperationalError
from rest_framework.permissions import AllowAny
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
        resp = requests.get(
            "http://opensandbox:8090/health",
            timeout=2,
        )

        return "healthy" if resp.status_code == 200 else "unhealthy"

    except requests.RequestException:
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
                        "backend": "healthy",
                        "postgres": "healthy",
                        "opensandbox": "healthy",
                    },
                ),
                OpenApiExample(
                    "Opensandbox Unhealthy",
                    value={
                        "service": "ndm-backend",
                        "backend": "healthy",
                        "postgres": "healthy",
                        "opensandbox": "unhealthy",
                    },
                ),
                OpenApiExample(
                    "Postgres Unhealthy",
                    value={
                        "service": "ndm-backend",
                        "backend": "healthy",
                        "postgres": "unhealthy",
                        "opensandbox": "healthy",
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
    """
    API View to check the health of the backend, postgres and opensandbox.
    """
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        postgres_status = check_postgres()
        opensandbox_status = check_opensandbox()

        return Response(
            {
                "service": "ndm-backend",
                "backend": "healthy",
                "postgres": postgres_status,
                "opensandbox": opensandbox_status,
            },
            status=status.HTTP_200_OK,
        )

