from django.urls import path
from monitoring.views import uptime_view, UptimeAPIView

urlpatterns = [

    path("uptime/", uptime_view, name="uptime"),
    path("api/uptime/", UptimeAPIView.as_view(), name="api-uptime"),
]