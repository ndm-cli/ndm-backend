import os
import requests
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
    description="Returns the current backend status.",
    responses={
        200: OpenApiResponse(
            response=HealthCheckResponseSerializer,
            description="Backend is healthy.",
            examples=[
                OpenApiExample(
                    "Healthy",
                    value={
                        "status": "ok",
                        "service": "ndm-backend",
                    },
                )
            ],
        )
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