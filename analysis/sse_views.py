from adrf.views import APIView
from rest_framework.response import Response

from analysis.services import get_job_status, get_job_result


class AnalysisStatusAPIView(APIView):

    async def get(self, request, job_id):
        status = get_job_status(job_id)

        if status is None:
            return Response(
                {"error": "Job not found"},
                status=404,
            )

        return Response(status)

class AnalysisResultAPIView(APIView):

    async def get(self, request, job_id):
        result = get_job_result(job_id)

        if result is None:
            return Response(
                {"error": "Result not found"},
                status=404,
            )

        return Response(result)