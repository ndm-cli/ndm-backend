from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

# Create your views here.

class HealthCheckView(APIView):
    def get(self, request):
        return Response(
            {
                "status": "ok",
                "service": "ndm-backend",
            },
            status=status.HTTP_200_OK,
        )