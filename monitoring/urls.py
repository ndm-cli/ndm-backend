from django.urls import path
from monitoring.views import UptimeView

urlpatterns = [

    path("uptime/", UptimeView.as_view(), name="uptime"),
]