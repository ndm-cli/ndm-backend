from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from drf_spectacular.utils import (
    extend_schema,
    OpenApiResponse,
    OpenApiExample,
)

from core.serializers import HealthCheckResponseSerializer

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
        return Response(
            {
                "status": "ok",
                "service": "ndm-backend",
            },
            status=status.HTTP_200_OK,
        )

class UptimeView(APIView):
    """
    Returns the uptime of the backend.
    """

    def get(self, request):
        return render(request, "uptime.html")