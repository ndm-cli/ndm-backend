from django.urls import path
from analysis.views import AnalyzeAPIView
from analysis.status_view import AnalysisStatusAPIView

urlpatterns = [
    path('analyze/', AnalyzeAPIView.as_view(), name='analyze'),
    path('status/<uuid:job_id>/', AnalysisStatusAPIView.as_view(), name='analysis_status')
]