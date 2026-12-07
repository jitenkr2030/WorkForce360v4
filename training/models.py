"""Training & development."""
from django.db import models
from core.models import TenantOwnedModel, TimeStampedModel
from core.managers import TenantManager


class Course(TenantOwnedModel):
    name = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    duration_hours = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    instructor = models.CharField(max_length=160, blank=True)
    is_online = models.BooleanField(default=False)
    url = models.URLField(blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["name"]


class TrainingSession(TenantOwnedModel):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="sessions")
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    location = models.CharField(max_length=160, blank=True)
    capacity = models.PositiveIntegerField(default=20)
    enrolled_count = models.PositiveIntegerField(default=0)

    objects = TenantManager()


class TrainingEnrollment(TenantOwnedModel):
    STATUS = [("enrolled", "Enrolled"), ("attended", "Attended"),
              ("completed", "Completed"), ("dropped", "Dropped")]
    session = models.ForeignKey(TrainingSession, on_delete=models.CASCADE, related_name="enrollments")
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="trainings")
    status = models.CharField(max_length=12, choices=STATUS, default="enrolled")
    score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    certified_at = models.DateField(null=True, blank=True)

    objects = TenantManager()

    class Meta:
        unique_together = ("tenant", "session", "employee")


class Assessment(TenantOwnedModel):
    """A test / exam attached to a training course."""
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="assessments")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    duration_minutes = models.PositiveIntegerField(default=60)
    passing_score_percent = models.PositiveIntegerField(default=70)
    max_attempts = models.PositiveIntegerField(default=2)
    is_active = models.BooleanField(default=True)

    objects = TenantManager()

    class Meta:
        ordering = ["title"]


class AssessmentQuestion(TenantOwnedModel):
    """Multiple-choice question for an assessment."""
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name="questions")
    text = models.TextField()
    option_a = models.CharField(max_length=240)
    option_b = models.CharField(max_length=240)
    option_c = models.CharField(max_length=240, blank=True)
    option_d = models.CharField(max_length=240, blank=True)
    correct_option = models.CharField(max_length=1, choices=[("a","A"),("b","B"),("c","C"),("d","D")], default="a")
    marks = models.PositiveIntegerField(default=1)
    order = models.PositiveIntegerField(default=0)

    objects = TenantManager()

    class Meta:
        ordering = ["order"]


class AssessmentAttempt(TenantOwnedModel):
    """An employee's attempt at an assessment."""
    STATUS = [("in_progress", "In Progress"), ("submitted", "Submitted"),
              ("graded", "Graded"), ("passed", "Passed"), ("failed", "Failed")]
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name="attempts")
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="assessment_attempts")
    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    answers = models.JSONField(default=dict, help_text='{"question_id": "a", ...}')
    score = models.PositiveIntegerField(default=0)
    max_score = models.PositiveIntegerField(default=0)
    score_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    status = models.CharField(max_length=14, choices=STATUS, default="in_progress")

    objects = TenantManager()

    class Meta:
        ordering = ["-started_at"]
