from django.urls import path
from . import views
from .assessment_views import (
    AssessmentsIndexView, AssessmentDetailView,
    StartAttemptView, TakeAttemptView, AttemptResultView,
)

app_name = "training"

urlpatterns = [
    path("", views.CourseListView.as_view(), name="index"),
    path("create/", views.CourseCreateView.as_view(), name="create"),
    path("export/", views.export_training, name="export"),
    path("<int:pk>/", views.CourseDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.CourseUpdateView.as_view(), name="edit"),
    path("<int:pk>/delete/", views.CourseDeleteView.as_view(), name="delete"),
    # Assessments
    path("assessments/", AssessmentsIndexView.as_view(), name="assessments"),
    path("assessment/<int:pk>/", AssessmentDetailView.as_view(), name="assessment_detail"),
    path("assessment/<int:pk>/start/", StartAttemptView.as_view(), name="start_attempt"),
    path("attempt/<int:attempt_id>/take/", TakeAttemptView.as_view(), name="take_attempt"),
    path("attempt/<int:attempt_id>/result/", AttemptResultView.as_view(), name="attempt_result"),
]
