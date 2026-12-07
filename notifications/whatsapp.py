"""
WhatsApp Business API integration.

Production setup:
1. Meta Business account + WhatsApp Business API access
2. Phone number registered & verified
3. Templates pre-approved in WhatsApp Manager
4. Set env vars: WHATSAPP_API_VERSION, WHATSAPP_PHONE_NUMBER_ID, WHATSAPP_ACCESS_TOKEN

This module provides:
* send_template_message(employee, template_name, params) — sends a pre-approved template
* send_text_message(phone, body) — sends free-form text (only works within 24h session)
* Templates seeded for common HR notifications (leave approval, payslip ready,
  attendance reminder, onboarding welcome)
"""
import os
import json
import urllib.request
import urllib.error
from datetime import timezone

from django.conf import settings
from django.utils import timezone as djtz

from .models import (
    WhatsAppTemplate, WhatsAppOptIn, WhatsAppLog,
    Notification, EmailLog, SMSLog,
)


WA_API_VERSION = os.environ.get("WHATSAPP_API_VERSION", "v18.0")
WA_PHONE_NUMBER_ID = os.environ.get("WHATSAPP_PHONE_NUMBER_ID", "")
WA_ACCESS_TOKEN = os.environ.get("WHATSAPP_ACCESS_TOKEN", "")
WA_API_URL = f"https://graph.facebook.com/{WA_API_VERSION}/{WA_PHONE_NUMBER_ID}/messages"


# Default templates to seed on first run
DEFAULT_TEMPLATES = [
    {
        "name": "leave_approval_notification",
        "template_id": "leave_approval_notification",
        "category": "utility",
        "body": "Hi {{1}}, your leave request from {{2}} to {{3}} has been {{4}}. Reason: {{5}}",
    },
    {
        "name": "payslip_ready",
        "template_id": "payslip_ready_notification",
        "category": "utility",
        "body": "Hi {{1}}, your payslip for {{2}} is ready. Net pay: {{3}}. View at {{4}}",
    },
    {
        "name": "attendance_reminder",
        "template_id": "attendance_reminder_daily",
        "category": "utility",
        "body": "Hi {{1}}, this is a reminder to mark your attendance for today.",
    },
    {
        "name": "onboarding_welcome",
        "template_id": "onboarding_welcome",
        "category": "marketing",
        "body": "Welcome to {{1}}, {{2}}! Your onboarding starts on {{3}}. Please complete your joining formalities.",
    },
    {
        "name": "probation_ending",
        "template_id": "probation_ending_reminder",
        "category": "utility",
        "body": "Hi {{1}}, your probation period ends on {{2}}. Please connect with your manager for the confirmation review.",
    },
    {
        "name": "payroll_processed",
        "template_id": "payroll_processed_notification",
        "category": "utility",
        "body": "Payroll for {{1}} has been processed. Total net payable: {{2}} for {{3}} employees.",
    },
]


def seed_default_templates(tenant):
    """Seed the default WhatsApp templates for a tenant."""
    for tpl in DEFAULT_TEMPLATES:
        WhatsAppTemplate.objects.get_or_create(
            tenant=tenant, name=tpl["name"],
            defaults={
                "template_id": tpl["template_id"],
                "category": tpl["category"],
                "body": tpl["body"],
                "language": "en",
            },
        )


def is_whatsapp_configured():
    return bool(WA_ACCESS_TOKEN and WA_PHONE_NUMBER_ID)


def normalize_phone(phone):
    """Normalize to international format without +, leading 0, etc."""
    p = (phone or "").strip().replace("-", "").replace(" ", "").replace("+", "")
    if len(p) == 10:
        return f"91{p}"  # default India
    return p


def send_template_message(employee, template_name, params):
    """
    Send a WhatsApp template message to an employee.
    Returns (success: bool, log: WhatsAppLog).

    params: list of strings to fill {{1}}, {{2}}, ... placeholders.
    """
    tenant = employee.tenant
    template = WhatsAppTemplate.objects.filter(
        tenant=tenant, name=template_name, is_active=True,
    ).first()
    if not template:
        return False, None

    # Check opt-in
    optin = WhatsAppOptIn.objects.filter(
        employee=employee, opted_in=True,
    ).first()
    if not optin:
        return False, None

    phone = normalize_phone(optin.phone or employee.phone)
    if not phone:
        return False, None

    # Build body for logging
    body = template.body
    for i, p in enumerate(params, start=1):
        body = body.replace(f"{{{{{i}}}}}", str(p))

    log = WhatsAppLog.objects.create(
        tenant=tenant,
        recipient=phone,
        template=template,
        body=body,
        status="queued",
    )

    if not is_whatsapp_configured():
        log.status = "skipped"
        log.error = "WhatsApp not configured"
        log.save()
        return False, log

    # Build payload
    components = [{
        "type": "body",
        "parameters": [{"type": "text", "text": str(p)} for p in params],
    }]
    payload = {
        "messaging_product": "whatsapp",
        "to": phone,
        "type": "template",
        "template": {
            "name": template.template_id,
            "language": {"code": template.language},
            "components": components,
        },
    }

    try:
        req = urllib.request.Request(
            WA_API_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {WA_ACCESS_TOKEN}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        log.message_id = data.get("messages", [{}])[0].get("id", "")
        log.status = "sent"
        log.sent_at = djtz.now()
        log.save()
        return True, log
    except urllib.error.HTTPError as e:
        log.status = "failed"
        log.error = e.read().decode("utf-8", errors="ignore")
        log.save()
        return False, log
    except Exception as e:
        log.status = "failed"
        log.error = str(e)
        log.save()
        return False, log


def send_text_message(phone, body, tenant=None):
    """Send free-form text. Only works within 24h customer service window."""
    phone = normalize_phone(phone)
    log = WhatsAppLog.objects.create(
        tenant=tenant, recipient=phone, body=body, status="queued",
    )
    if not is_whatsapp_configured():
        log.status = "skipped"
        log.error = "WhatsApp not configured"
        log.save()
        return False, log
    payload = {
        "messaging_product": "whatsapp",
        "to": phone,
        "type": "text",
        "text": {"body": body},
    }
    try:
        req = urllib.request.Request(
            WA_API_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {WA_ACCESS_TOKEN}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        log.message_id = data.get("messages", [{}])[0].get("id", "")
        log.status = "sent"
        log.sent_at = djtz.now()
        log.save()
        return True, log
    except Exception as e:
        log.status = "failed"
        log.error = str(e)
        log.save()
        return False, log


def notify_employee_whatsapp(employee, template_name, params):
    """High-level: try WhatsApp first, fall back to in-app Notification."""
    ok, _ = send_template_message(employee, template_name, params)
    if not ok and employee.user_id:
        # Fall back to in-app notification
        from .models import notify_employee
        notify_employee(
            employee,
            title=f"WhatsApp: {template_name.replace('_', ' ').title()}",
            body=" ".join(str(p) for p in params),
            category="whatsapp_fallback",
        )
