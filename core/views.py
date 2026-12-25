import redis
import requests
from django.conf import settings
from django.db import connections
from django.db.utils import OperationalError
from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiResponse,
    extend_schema,
)
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core.serializers import BackendModeResponseSerializer, HealthCheckResponseSerializer


# Helper Functions
def check_postgres():
    try:
        connection = connections["default"]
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


def check_redis():
    REDIS_CONTAINER_NAME = settings.REDIS_CONTAINER_NAME

    client = redis.Redis.from_url(
        f"redis://{REDIS_CONTAINER_NAME}:6379",
        password=settings.REDIS_PASSWORD,
        socket_connect_timeout=2,
        socket_timeout=2,
    )

    try:
        response = client.ping()
        return "healthy" if response is True else "unhealthy"
    except redis.exceptions.RedisError:
        return "unhealthy"
    finally:
        client.close()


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
                        "redis": "healthy",
                    },
                ),
                OpenApiExample(
                    "Opensandbox Unhealthy",
                    value={
                        "service": "ndm-backend",
                        "backend": "healthy",
                        "postgres": "healthy",
                        "opensandbox": "unhealthy",
                        "redis": "healthy",
                    },
                ),
                OpenApiExample(
                    "Postgres Unhealthy",
                    value={
                        "service": "ndm-backend",
                        "backend": "healthy",
                        "postgres": "unhealthy",
                        "opensandbox": "healthy",
                        "redis": "healthy",
                    },
                ),
                OpenApiExample(
                    "Redis Unhealthy",
                    value={
                        "service": "ndm-backend",
                        "backend": "healthy",
                        "postgres": "healthy",
                        "opensandbox": "healthy",
                        "redis": "unhealthy",
                    },
                ),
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
    API View to check the health of the backend, postgres, opensandbox and redis.
    """

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        postgres_status = check_postgres()
        opensandbox_status = check_opensandbox()
        redis_status = check_redis()

        return Response(
            {
                "service": "ndm-backend",
                "backend": "healthy",
                "postgres": postgres_status,
                "opensandbox": opensandbox_status,
                "redis": redis_status,
            },
            status=status.HTTP_200_OK,
        )


@extend_schema(
    summary="Backend mode",
    description="Returns the current backend mode (COLLECTOR or DELETE_LOGS).",
    responses={
        200: OpenApiResponse(
            response=BackendModeResponseSerializer,
            description="Backend mode retrieved successfully.",
            examples=[
                OpenApiExample(
                    "Collector Mode",
                    value={
                        "collector_mode": True,
                        "delete_logs": False,
                    },
                ),
                OpenApiExample(
                    "Delete Logs Mode",
                    value={
                        "collector_mode": False,
                        "delete_logs": True,
                    },
                ),
                OpenApiExample(
                    "Delete Logs off without Collector Mode",
                    value={
                        "collector_mode": False,
                        "delete_logs": False,
                    },
                ),
            ],
        ),
    },
)
class BackendModeEndpoint(APIView):
    """
    API View to check the current backend mode (COLLECTOR or DELETE_LOGS).
    """

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):

        return Response(
            {
                "collector_mode": settings.COLLECTOR_MODE,
                "delete_logs": settings.DELETE_LOGS if not settings.COLLECTOR_MODE else False,
            },
            status=status.HTTP_200_OK,
        )
