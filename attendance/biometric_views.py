"""Biometric device management + sync API endpoint."""
import datetime as dt
from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views.generic import ListView, CreateView, TemplateView

from core.crud import TenantScopedCRUDMixin
from employees.models import Employee
from .models import BiometricDevice, BiometricPunchQueue, PunchRecord, Attendance


class BiometricIndexView(LoginRequiredMixin, TemplateView):
    template_name = "attendance/biometric.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        if tenant is None:
            return ctx
        ctx.update({
            "page_title": "Biometric Devices",
            "devices": BiometricDevice.objects.for_tenant(tenant),
            "pending_punches": BiometricPunchQueue.objects.for_tenant(tenant).filter(is_processed=False).count(),
            "recent_punches": BiometricPunchQueue.objects.for_tenant(tenant).order_by("-punch_time")[:15],
        })
        return ctx


class BiometricDeviceForm(forms.ModelForm):
    class Meta:
        model = BiometricDevice
        fields = ["name", "serial_number", "device_type", "branch",
                  "ip_address", "port", "api_key", "firmware_version",
                  "location_description", "is_active"]

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if tenant:
            from organization.models import Branch
            self.fields["branch"].queryset = Branch.objects.for_tenant(tenant).filter(is_active=True)
        for f in self.fields.values():
            if "class" not in f.widget.attrs:
                f.widget.attrs.update({"class": "form-control"})
        self.fields["is_active"].widget.attrs.update({"class": "form-check-input"})


class BiometricDeviceCreateView(LoginRequiredMixin, CreateView):
    model = BiometricDevice
    form_class = BiometricDeviceForm
    template_name = "generic/form.html"
    success_url = reverse_lazy("attendance:biometric")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

    def form_valid(self, form):
        form.instance.tenant = self.request.tenant
        # Auto-generate API key if blank
        if not form.instance.api_key:
            from core.utils import generate_code
            form.instance.api_key = generate_code("BIO", 32)
        messages.success(self.request, f"Device added. API key: {form.instance.api_key}")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Register Biometric Device"
        ctx["list_url"] = "attendance:biometric"
        return ctx


@method_decorator(csrf_exempt, name="dispatch")
class BiometricPunchWebhook(View):
    """
    Public webhook — devices POST punches here with their API key.

    POST /attendance/biometric/punch/
    Body JSON: {
        "api_key": "BIO-XXXX",
        "biometric_user_id": "123",
        "punch_time": "2026-11-28T09:32:00",
        "punch_type": "in",        // optional, will be inferred if missing
        "verify_mode": "fingerprint"
    }
    """
    def post(self, request):
        import json
        try:
            data = json.loads(request.body)
        except Exception:
            return JsonResponse({"error": "invalid JSON"}, status=400)

        api_key = data.get("api_key")
        if not api_key:
            return JsonResponse({"error": "api_key required"}, status=400)

        device = BiometricDevice.objects.filter(api_key=api_key, is_active=True).first()
        if not device:
            return JsonResponse({"error": "invalid api_key"}, status=403)

        biometric_user_id = data.get("biometric_user_id")
        punch_time_str = data.get("punch_time")
        if not biometric_user_id or not punch_time_str:
            return JsonResponse({"error": "biometric_user_id and punch_time required"}, status=400)

        # Parse time
        try:
            punch_time = dt.datetime.fromisoformat(punch_time_str)
            if timezone.is_naive(punch_time):
                punch_time = timezone.make_aware(punch_time)
        except Exception:
            return JsonResponse({"error": "invalid punch_time"}, status=400)

        # Try to match the biometric_user_id to an Employee
        employee = Employee.objects.filter(
            tenant=device.tenant, biometric_id=biometric_user_id, is_active=True,
        ).first()

        queue_entry = BiometricPunchQueue.objects.create(
            tenant=device.tenant,
            device=device,
            biometric_user_id=biometric_user_id,
            employee=employee,
            punch_time=punch_time,
            punch_type=data.get("punch_type", "in"),
            verify_mode=data.get("verify_mode", "fingerprint"),
        )

        # Synchronous processing (in production, offload to Celery)
        try:
            process_biometric_punch(queue_entry.id)
            return JsonResponse({"status": "processed", "queue_id": queue_entry.id})
        except Exception as e:
            return JsonResponse({"status": "queued", "queue_id": queue_entry.id, "error": str(e)}, status=202)


def process_biometric_punch(queue_id):
    """Convert a BiometricPunchQueue row into PunchRecord + Attendance."""
    from decimal import Decimal
    queue = BiometricPunchQueue.objects.get(id=queue_id)
    if queue.is_processed or queue.employee_id is None:
        queue.error = "Employee not mapped" if queue.employee_id is None else "Already processed"
        queue.save()
        return

    emp = queue.employee
    today = queue.punch_time.date()

    # Create PunchRecord
    last_punch = PunchRecord.objects.filter(
        tenant=queue.tenant, employee=emp,
    ).order_by("-punch_time").first()
    punch_type = queue.punch_type
    if not punch_type or punch_type == "in":
        if last_punch and last_punch.punch_type == "in" and last_punch.punch_time.date() == today:
            punch_type = "out"

    PunchRecord.objects.create(
        tenant=queue.tenant, employee=emp,
        punch_time=queue.punch_time, punch_type=punch_type,
        source="biometric",
    )

    # Update Attendance
    attendance, _ = Attendance.objects.get_or_create(
        tenant=queue.tenant, employee=emp, date=today,
        defaults={"status": "present"},
    )
    if punch_type == "in":
        attendance.check_in = queue.punch_time
    else:
        attendance.check_out = queue.punch_time
        if attendance.check_in:
            worked = (queue.punch_time - attendance.check_in).total_seconds() / 3600
            attendance.worked_hours = Decimal(str(round(worked, 2)))
    attendance.save()

    queue.is_processed = True
    queue.processed_at = timezone.now()
    queue.save()


class SyncDevicesView(LoginRequiredMixin, View):
    """Admin-triggered sync — processes all pending punches."""
    def post(self, request):
        tenant = request.tenant
        pending = BiometricPunchQueue.objects.for_tenant(tenant).filter(is_processed=False)
        count = 0
        for q in pending:
            try:
                process_biometric_punch(q.id)
                count += 1
            except Exception:
                pass
        messages.success(request, f"Synced {count} pending punches.")
        return redirect("attendance:biometric")
