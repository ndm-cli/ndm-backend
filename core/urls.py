from django.urls import include, path

from core.views import HealthCheckView

urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="health"),
    path("", include("analysis.urls")),
]
