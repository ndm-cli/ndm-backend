from django.shortcuts import render
from monitoring.services import build_uptime_response
from monitoring.models import Monitor
from rest_framework.views import APIView
from rest_framework.response import Response
from monitoring.openapi import UPTIME_SCHEMA
# Create your views here.

def uptime_view(request):
    monitors = Monitor.objects.filter(enabled=True)

    uptimes = [
        build_uptime_response(monitor)
        for monitor in monitors
    ]

    return render(request, "uptime2.html", {"uptimes": uptimes})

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
