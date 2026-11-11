from django.shortcuts import render
from rest_framework.response import Response
from rest_framework.views import APIView

from monitoring.models import Monitor
from monitoring.openapi import UPTIME_SCHEMA
from monitoring.services import build_uptime_response

# Create your views here.

def uptime_view(request):
    """
    View to display uptime information for all enabled monitors.
    :param request:
    :return:
    """
    monitors = Monitor.objects.filter(enabled=True)

    uptimes = [
        build_uptime_response(monitor)
        for monitor in monitors
    ]

    return render(request, "uptime.html", {"uptimes": uptimes})

@UPTIME_SCHEMA
class UptimeAPIView(APIView):
    """
    API View to get uptime information for all enabled monitors.
    """
    def get(self, request):
        monitors = Monitor.objects.filter(enabled=True)

        uptimes = [
            build_uptime_response(monitor)
            for monitor in monitors
        ]

        return Response(uptimes)
