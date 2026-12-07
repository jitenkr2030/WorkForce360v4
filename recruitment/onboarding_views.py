"""Onboarding checklist + background verification views."""
import datetime as dt
from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import ListView, CreateView, DetailView, TemplateView

from core.crud import TenantScopedCRUDMixin
from employees.models import Employee
from .onboarding_models import (
    OnboardingChecklist, OnboardingTask, EmployeeOnboardingTask,
    BackgroundVerification,
)


class OnboardingIndexView(LoginRequiredMixin, TemplateView):
    template_name = "recruitment/onboarding.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        if tenant is None:
            return ctx
        today = dt.date.today()
        # Employees who joined in last 60 days
        new_hires = Employee.objects.for_tenant(tenant).filter(
            joining_date__gte=today - dt.timedelta(days=60),
            is_active=True,
        ).order_by("-joining_date")
        ctx.update({
            "page_title": "Onboarding",
            "new_hires": new_hires,
            "checklists": OnboardingChecklist.objects.for_tenant(tenant),
        })
        # Per-employee onboarding completion
        for emp in new_hires:
            emp.onboarding_tasks = EmployeeOnboardingTask.objects.for_tenant(tenant).filter(employee=emp)
            emp.onboarding_done = emp.onboarding_tasks.filter(status="completed").count()
            emp.onboarding_total = emp.onboarding_tasks.count()
        return ctx


class ChecklistCreateView(LoginRequiredMixin, CreateView):
    model = OnboardingChecklist
    fields = ["name", "description", "applicable_to_employee_types", "is_active"]
    template_name = "generic/form.html"
    success_url = reverse_lazy("recruitment:onboarding")

    def form_valid(self, form):
        form.instance.tenant = self.request.tenant
        messages.success(self.request, "Checklist created.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "New Onboarding Checklist"
        ctx["list_url"] = "recruitment:onboarding"
        return ctx


class EmployeeOnboardingDetailView(LoginRequiredMixin, TemplateView):
    template_name = "recruitment/employee_onboarding.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        emp = get_object_or_404(Employee, pk=self.kwargs["pk"], tenant=tenant)
        ctx["employee"] = emp
        ctx["tasks"] = EmployeeOnboardingTask.objects.for_tenant(tenant).filter(
            employee=emp,
        ).order_by("due_date")
        ctx["background_checks"] = BackgroundVerification.objects.for_tenant(tenant).filter(employee=emp)
        return ctx


class CompleteOnboardingTaskView(LoginRequiredMixin, View):
    def post(self, request, pk):
        tenant = request.tenant
        task = get_object_or_404(EmployeeOnboardingTask, pk=pk, tenant=tenant)
        task.status = "completed"
        task.completed_at = timezone.now()
        task.completed_by = request.user
        task.notes = request.POST.get("notes", "")
        task.save()
        messages.success(request, f"Task '{task.title}' marked complete.")
        return redirect("recruitment:employee_onboarding", pk=task.employee_id)


class InitiateOnboardingView(LoginRequiredMixin, View):
    """Apply default checklist tasks to a new employee."""
    def post(self, request, pk):
        tenant = request.tenant
        emp = get_object_or_404(Employee, pk=pk, tenant=tenant)
        default_checklist = OnboardingChecklist.objects.for_tenant(tenant).filter(is_active=True).first()
        if not default_checklist:
            # Use a sensible default task list
            default_tasks = [
                ("Collect ID proof & photo", "document", 3),
                ("Collect education certificates", "document", 5),
                ("Collect previous employment reliving letter", "document", 5),
                ("Open bank account / collect details", "document", 7),
                ("Allocate laptop", "asset", 2),
                ("Create email account", "system", 1),
                ("HR induction session", "training", 7),
                ("IT security training", "training", 14),
                ("Policy acknowledgement", "policy", 3),
                ("Manager introduction", "introduction", 1),
            ]
            for title, ttype, due_in_days in default_tasks:
                EmployeeOnboardingTask.objects.get_or_create(
                    tenant=tenant, employee=emp, title=title,
                    defaults={
                        "task_type": ttype,
                        "due_date": emp.joining_date + dt.timedelta(days=due_in_days),
                    },
                )
        else:
            for task in default_checklist.tasks.all():
                EmployeeOnboardingTask.objects.get_or_create(
                    tenant=tenant, employee=emp, task=task, title=task.title,
                    defaults={
                        "task_type": task.task_type,
                        "due_date": emp.joining_date + dt.timedelta(days=task.due_in_days),
                    },
                )
        messages.success(request, f"Onboarding checklist initiated for {emp.full_name}.")
        return redirect("recruitment:employee_onboarding", pk=emp.id)


# Background verification
class BackgroundVerificationForm(forms.ModelForm):
    class Meta:
        model = BackgroundVerification
        fields = ["employee", "check_type", "vendor", "expected_completion", "cost"]

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if tenant:
            self.fields["employee"].queryset = Employee.objects.for_tenant(tenant).filter(is_active=True)
        self.fields["expected_completion"].widget = forms.DateInput(attrs={"type": "date", "class": "form-control"})
        for f in self.fields.values():
            if "class" not in f.widget.attrs:
                f.widget.attrs.update({"class": "form-control"})


class BackgroundVerificationCreateView(LoginRequiredMixin, CreateView):
    model = BackgroundVerification
    form_class = BackgroundVerificationForm
    template_name = "generic/form.html"
    success_url = reverse_lazy("recruitment:onboarding")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

    def form_valid(self, form):
        form.instance.tenant = self.request.tenant
        messages.success(self.request, "Background verification initiated.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Initiate Background Verification"
        ctx["list_url"] = "recruitment:onboarding"
        return ctx


class UpdateVerificationStatusView(LoginRequiredMixin, View):
    def post(self, request, pk):
        tenant = request.tenant
        ver = get_object_or_404(BackgroundVerification, pk=pk, tenant=tenant)
        new_status = request.POST.get("status")
        if new_status in dict(BackgroundVerification.STATUS_CHOICES).keys():
            ver.status = new_status
            if new_status in ("clear", "red_flag", "discrepancy"):
                ver.completed_at = dt.date.today()
            ver.findings = request.POST.get("findings", "")
            ver.save()
            messages.success(request, f"Verification updated to {new_status}.")
        return redirect("recruitment:employee_onboarding", pk=ver.employee_id)
