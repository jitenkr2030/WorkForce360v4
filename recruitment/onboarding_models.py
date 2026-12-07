"""
Onboarding checklist + background verification models.

Lives in the `recruitment` app since both are post-offer, pre-active-employee.
"""
from django.db import models

from core.models import TenantOwnedModel, TimeStampedModel
from core.managers import TenantManager


class OnboardingChecklist(TenantOwnedModel):
    """Template of onboarding tasks applied to every new hire."""
    name = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    applicable_to_employee_types = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True)

    objects = TenantManager()

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class OnboardingTask(TenantOwnedModel):
    """A single task within a checklist."""
    CHECKLIST_TYPES = [
        ("document", "Document Collection"),
        ("asset", "Asset Allocation"),
        ("training", "Induction/Training"),
        ("introduction", "Introduction"),
        ("policy", "Policy Acknowledgement"),
        ("system", "System Access"),
        ("other", "Other"),
    ]
    checklist = models.ForeignKey(OnboardingChecklist, on_delete=models.CASCADE, related_name="tasks")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    task_type = models.CharField(max_length=14, choices=CHECKLIST_TYPES, default="document")
    order = models.PositiveIntegerField(default=0)
    is_mandatory = models.BooleanField(default=True)
    due_in_days = models.PositiveIntegerField(default=7, help_text="Due N days after joining")

    objects = TenantManager()

    class Meta:
        ordering = ["order"]


class EmployeeOnboardingTask(TenantOwnedModel):
    """Instance of an onboarding task assigned to an employee."""
    STATUS = [("pending", "Pending"), ("in_progress", "In Progress"),
              ("completed", "Completed"), ("skipped", "Skipped")]
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="onboarding_tasks")
    task = models.ForeignKey(OnboardingTask, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    title = models.CharField(max_length=200)
    task_type = models.CharField(max_length=14, default="document")
    status = models.CharField(max_length=14, choices=STATUS, default="pending")
    due_date = models.DateField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    completed_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    notes = models.TextField(blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["due_date"]


class BackgroundVerification(TenantOwnedModel):
    """Tracks background verification checks for a candidate/employee."""
    CHECK_TYPES = [
        ("education", "Education Verification"),
        ("employment", "Previous Employment"),
        ("address", "Address Verification"),
        ("criminal", "Criminal Record"),
        ("credit", "Credit History"),
        ("reference", "Reference Check"),
        ("drug", "Drug Test"),
        ("medical", "Medical Examination"),
        ("social", "Social Media Check"),
    ]
    STATUS = [
        ("initiated", "Initiated"), ("in_progress", "In Progress"),
        ("clear", "Clear"), ("red_flag", "Red Flag"),
        ("discrepancy", "Discrepancy Found"), ("cancelled", "Cancelled"),
    ]
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="background_checks")
    check_type = models.CharField(max_length=14, choices=CHECK_TYPES, default="employment")
    vendor = models.CharField(max_length=160, blank=True, help_text="Verification vendor name")
    initiated_at = models.DateField(auto_now_add=True)
    expected_completion = models.DateField(null=True, blank=True)
    completed_at = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=14, choices=STATUS, default="initiated", db_index=True)
    findings = models.TextField(blank=True)
    documents = models.FileField(upload_to="verification/", blank=True, null=True)
    cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    objects = TenantManager()

    class Meta:
        ordering = ["-initiated_at"]
        unique_together = ("tenant", "employee", "check_type")
