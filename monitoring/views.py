from django.shortcuts import render
from monitoring.services import build_uptime_response
from monitoring.models import Monitor
from monitoring.openapi import UPTIME_SCHEMA
# Create your views here.

def uptime_view(request):
    monitors = Monitor.objects.filter(enabled=True)

    uptimes = [
        build_uptime_response(monitor)
        for monitor in monitors
    ]

    return render(request, "uptime.html", {"uptimes": uptimes})
