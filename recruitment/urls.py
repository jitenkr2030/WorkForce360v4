from django.urls import path
from . import views
from .onboarding_views import (
    OnboardingIndexView, ChecklistCreateView, EmployeeOnboardingDetailView,
    CompleteOnboardingTaskView, InitiateOnboardingView,
    BackgroundVerificationCreateView, UpdateVerificationStatusView,
)

app_name = "recruitment"

urlpatterns = [
    path("", views.RecruitmentIndexView.as_view(), name="index"),
    path("create/", views.JobCreateView.as_view(), name="create"),
    # Onboarding
    path("onboarding/", OnboardingIndexView.as_view(), name="onboarding"),
    path("onboarding/checklist/", ChecklistCreateView.as_view(), name="checklist_create"),
    path("onboarding/<int:pk>/", EmployeeOnboardingDetailView.as_view(), name="employee_onboarding"),
    path("onboarding/<int:pk>/initiate/", InitiateOnboardingView.as_view(), name="initiate_onboarding"),
    path("onboarding/task/<int:pk>/complete/", CompleteOnboardingTaskView.as_view(), name="complete_task"),
    # Background verification
    path("verification/new/", BackgroundVerificationCreateView.as_view(), name="verification_create"),
    path("verification/<int:pk>/status/", UpdateVerificationStatusView.as_view(), name="verification_status"),
]
