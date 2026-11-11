from django.urls import path

from monitoring.views import UptimeAPIView, uptime_view

urlpatterns = [
    path("uptime/", uptime_view, name="uptime"),
    path("api/uptime/", UptimeAPIView.as_view(), name="api-uptime"),
]
