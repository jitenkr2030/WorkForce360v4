from django.urls import path
from . import views

app_name = "ai"

urlpatterns = [
    path("", views.AIAssistantView.as_view(), name="index"),
    path("ask/", views.AskView.as_view(), name="ask"),
    path("anomalies/", views.AnomaliesView.as_view(), name="anomalies"),
    path("report/", views.ReportGeneratorView.as_view(), name="report"),
    path("tools/", views.ToolsView.as_view(), name="tools"),
    path("tools/generate-jd/", views.GenerateJDView.as_view(), name="generate_jd"),
    path("tools/interview-questions/", views.InterviewQuestionsView.as_view(), name="interview_questions"),
    path("tools/draft-review/", views.DraftReviewView.as_view(), name="draft_review"),
]
