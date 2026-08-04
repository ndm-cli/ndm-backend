from django.urls import path
from analysis.views import AnalyzeAPIView

urlpatterns = [
    path('analyze/', AnalyzeAPIView.as_view(), name='analyze'),
]