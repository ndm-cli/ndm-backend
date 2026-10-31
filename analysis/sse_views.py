import asyncio
import json

from adrf.views import APIView
from rest_framework.response import Response

from django.http import JsonResponse, StreamingHttpResponse
from django.views import View

from analysis.services import get_job_status, get_job_result

from asgiref.sync import sync_to_async

from rest_framework.negotiation import BaseContentNegotiation

class IgnoreContentNegotiation(BaseContentNegotiation):
    def select_parser(self, request, parsers):
        return parsers[0] if parsers else None

    def select_renderer(self, request, renderers, format_suffix=None):
        renderer = renderers[0]
        return renderer, renderer.media_type


TERMINAL_STATUSES = {
    "complete",
    "failed",
    "failed_to_complete",
    "timeout",
    "queue_full",
}


class AnalysisStatusAPIView(View):
    """
    A view that streams the status of a job using Server-Sent Events (SSE).
    """
    async def get(self, request, job_id):
        # Check whether the job exists before opening the stream.
        status = await sync_to_async(
            get_job_status,
            thread_sensitive=False,
        )(job_id)

        if status is None:
            return JsonResponse(
                {"error": "Job not found"},
                status=404,
            )

        async def event_stream():
            last_status = None

            while True:
                status = await sync_to_async(
                    get_job_status,
                    thread_sensitive=False,
                )(job_id)

                if status is None:
                    yield (
                        "event: error\n"
                        'data: {"error": "Job not found"}\n\n'
                    )
                    break

                # Support either a string or a dictionary status.
                status_value = (
                    status.get("status")
                    if isinstance(status, dict)
                    else status
                )

                if status != last_status:
                    event_data = json.dumps({
                        "job_id": str(job_id),
                        "status": status,
                    })

                    yield (
                        "event: status\n"
                        f"data: {event_data}\n\n"
                    )

                    last_status = status

                if status_value in TERMINAL_STATUSES:
                    result = await sync_to_async(
                        get_job_result,
                        thread_sensitive=False,
                    )(job_id)

                    event_data = json.dumps({
                        "job_id": str(job_id),
                        "status": status,
                        "result": result,
                    })

                    yield (
                        "event: completed\n"
                        f"data: {event_data}\n\n"
                    )

                    break

                # Keep the connection open and check for changes.
                await asyncio.sleep(1)

        response = StreamingHttpResponse(
            event_stream(),
            content_type="text/event-stream",
        )
        response["Cache-Control"] = "no-cache"
        response["X-Accel-Buffering"] = "no"

        return response

class AnalysisResultAPIView(APIView):
    """
    A view that returns the result of a completed job.
    """
    async def get(self, request, job_id):
        result = get_job_result(job_id)

        if result is None:
            return Response(
                {"error": "Result not found"},
                status=404,
            )

        return Response(result)