"""Training assessment views + onboarding + document generation."""
import datetime as dt
from decimal import Decimal

from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import ListView, CreateView, DetailView, TemplateView

from core.crud import TenantScopedCRUDMixin
from employees.models import Employee
from .models import Course, TrainingSession, TrainingEnrollment
from .models import Assessment, AssessmentQuestion, AssessmentAttempt


class AssessmentsIndexView(LoginRequiredMixin, TemplateView):
    template_name = "training/assessments.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        if tenant:
            ctx["assessments"] = Assessment.objects.for_tenant(tenant).filter(is_active=True).select_related("course")
            ctx["my_attempts"] = AssessmentAttempt.objects.filter(
                employee__user=self.request.user, tenant=tenant,
            ).order_by("-started_at")[:10] if not self.request.user.is_superuser else []
        ctx["page_title"] = "Assessments"
        return ctx


class AssessmentDetailView(LoginRequiredMixin, DetailView):
    template_name = "training/assessment_detail.html"
    context_object_name = "assessment"

    def get_queryset(self):
        return Assessment.objects.for_tenant(self.request.tenant).prefetch_related("questions")


class StartAttemptView(LoginRequiredMixin, View):
    """Start a new assessment attempt."""
    def post(self, request, pk):
        tenant = request.tenant
        assessment = get_object_or_404(Assessment, pk=pk, tenant=tenant, is_active=True)
        try:
            emp = Employee.objects.get(user=request.user, tenant=tenant)
        except Employee.DoesNotExist:
            messages.error(request, "Employee profile required.")
            return redirect("training:assessments")

        # Check attempt count
        existing = AssessmentAttempt.objects.for_tenant(tenant).filter(
            assessment=assessment, employee=emp,
        ).count()
        if existing >= assessment.max_attempts:
            messages.error(request, "Max attempts reached.")
            return redirect("training:assessments")

        attempt = AssessmentAttempt.objects.create(
            tenant=tenant, assessment=assessment, employee=emp,
            max_score=sum(q.marks for q in assessment.questions.all()),
        )
        return redirect("training:take_attempt", attempt_id=attempt.id)


class TakeAttemptView(LoginRequiredMixin, TemplateView):
    template_name = "training/take_attempt.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        attempt = get_object_or_404(AssessmentAttempt, pk=self.kwargs["attempt_id"], tenant=tenant)
        ctx["attempt"] = attempt
        ctx["questions"] = attempt.assessment.questions.all().order_by("order")
        return ctx

    def post(self, request, attempt_id):
        tenant = request.tenant
        attempt = get_object_or_404(AssessmentAttempt, pk=attempt_id, tenant=tenant)
        answers = {}
        score = 0
        for q in attempt.assessment.questions.all():
            ans = request.POST.get(f"q_{q.id}")
            if ans:
                answers[str(q.id)] = ans
                if ans == q.correct_option:
                    score += q.marks
        attempt.answers = answers
        attempt.score = score
        attempt.score_percent = (Decimal(score) / Decimal(attempt.max_score) * 100) if attempt.max_score else 0
        attempt.status = "passed" if attempt.score_percent >= attempt.assessment.passing_score_percent else "failed"
        attempt.submitted_at = timezone.now()
        attempt.save()
        messages.success(request, f"Assessment submitted. Score: {attempt.score_percent}% — {attempt.status.upper()}")
        return redirect("training:attempt_result", attempt_id=attempt.id)


class AttemptResultView(LoginRequiredMixin, DetailView):
    template_name = "training/result.html"
    context_object_name = "attempt"

    def get_queryset(self):
        return AssessmentAttempt.objects.for_tenant(self.request.tenant).select_related(
            "assessment", "employee",
        )
