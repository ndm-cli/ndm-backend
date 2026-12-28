from django.urls import include, path

from core.views import BackendModeEndpoint, HealthCheckView

urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="health"),
    path("backend-mode/", BackendModeEndpoint.as_view(), name="backend-mode"),
    path("", include("analysis.urls")),
]
