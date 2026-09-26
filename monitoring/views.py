from django.shortcuts import render
from rest_framework.views import APIView


# Create your views here.

class UptimeView(APIView):
    """
    Returns the uptime of the backend.
    """

    def get(self, request):
        return render(request, "uptime.html")
