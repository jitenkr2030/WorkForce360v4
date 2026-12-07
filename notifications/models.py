"""Notifications — internal + email/SMS/WhatsApp logs."""
from django.db import models

from core.models import TenantOwnedModel, TimeStampedModel
from core.managers import TenantManager


class Notification(TenantOwnedModel):
    recipient = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=200)
    body = models.TextField()
    category = models.CharField(max_length=40, default="general")
    link = models.CharField(max_length=240, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)

    objects = TenantManager()

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["recipient", "is_read"])]


class EmailLog(TimeStampedModel):
    tenant = models.ForeignKey("tenants.Organization", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    recipient = models.EmailField()
    subject = models.CharField(max_length=240)
    body = models.TextField()
    status = models.CharField(max_length=20, default="queued")
    sent_at = models.DateTimeField(null=True, blank=True)
    error = models.TextField(blank=True)


class SMSLog(TimeStampedModel):
    tenant = models.ForeignKey("tenants.Organization", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    recipient = models.CharField(max_length=20)
    body = models.CharField(max_length=240)
    status = models.CharField(max_length=20, default="queued")
    sent_at = models.DateTimeField(null=True, blank=True)


class WhatsAppTemplate(TimeStampedModel):
    """Pre-approved WhatsApp Business message templates."""
    tenant = models.ForeignKey("tenants.Organization", on_delete=models.CASCADE, related_name="wa_templates", null=True, blank=True)
    name = models.CharField(max_length=80)
    template_id = models.CharField(max_length=120, help_text="WhatsApp Business template ID")
    category = models.CharField(max_length=40, default="utility")
    language = models.CharField(max_length=10, default="en")
    body = models.TextField(help_text="Template body with {{1}}, {{2}} placeholders")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "WhatsApp Template"

    def __str__(self):
        return self.name


class WhatsAppOptIn(TimeStampedModel):
    """Employee opt-in for WhatsApp notifications."""
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="wa_optins")
    phone = models.CharField(max_length=20)
    opted_in = models.BooleanField(default=True)
    opted_in_at = models.DateTimeField(auto_now_add=True)
    opted_out_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("employee", "phone")


class WhatsAppLog(TimeStampedModel):
    tenant = models.ForeignKey("tenants.Organization", on_delete=models.SET_NULL, null=True, blank=True, related_name="wa_logs")
    recipient = models.CharField(max_length=20)
    template = models.ForeignKey(WhatsAppTemplate, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    body = models.TextField()
    status = models.CharField(max_length=20, default="queued")
    message_id = models.CharField(max_length=120, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    error = models.TextField(blank=True)


# --------------------------------------------------------------------------- #
# Notification dispatcher
# --------------------------------------------------------------------------- #
def notify_user(user, *, title, body, category="general", link=""):
    """Create an in-app Notification row."""
    tenant = getattr(user, "tenant", None)
    return Notification.objects.create(
        tenant=tenant, recipient=user, title=title, body=body,
        category=category, link=link,
    )


def notify_employee(employee, *, title, body, category="general", link=""):
    """Notify the user attached to an Employee, if any."""
    user = getattr(employee, "user", None)
    if user is None:
        return None
    return notify_user(user, title=title, body=body, category=category, link=link)
