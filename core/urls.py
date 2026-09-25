from django.urls import path, include

from core.views import HealthCheckView, UptimeView


urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="health"),
    path("uptime/", UptimeView.as_view(), name="uptime"),

    path("", include("analysis.urls")),
]