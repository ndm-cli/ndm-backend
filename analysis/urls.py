from django.urls import path

from analysis.sse_views import AnalysisResultAPIView, AnalysisStatusAPIView
from analysis.views import AnalyzeAPIView

urlpatterns = [
    path("analyze/", AnalyzeAPIView.as_view(), name="analyze"),
    path("status/<uuid:job_id>/", AnalysisStatusAPIView.as_view(), name="analysis_status"),
    path("result/<uuid:job_id>/", AnalysisResultAPIView.as_view(), name="analysis_result"),
]
