from django.urls import path
from monitoring.views import uptime_view

urlpatterns = [

    path("uptime/", uptime_view, name="uptime"),
]