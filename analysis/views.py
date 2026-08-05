from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from analysis.serializers import AnalyzeSerializer
from analysis.services import analyze_package
from analysis.services import resolve_package

# Create your views here.


class AnalyzeAPIView(APIView):
    def post(self, request):
        serializer = AnalyzeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        resolved = resolve_package(
            package=serializer.validated_data["package"],
            version=serializer.validated_data.get("version"),
        )
        package = resolved["package"]
        version = resolved["version"]

        result = analyze_package(
            package=package,
            version=version
        )

        return Response(result, status=status.HTTP_200_OK)