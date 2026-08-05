from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from analysis.serializers import AnalyzeSerializer
from analysis.sandbox import analyze_package

# Create your views here.


class AnalyzeAPIView(APIView):
    def post(self, request):
        serializer = AnalyzeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = analyze_package(
            package=serializer.validated_data["package"],
            version=serializer.validated_data.get("version")
        )

        return Response(result, status=status.HTTP_200_OK)