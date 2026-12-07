"""Meeting room calendar + facility request views."""
import datetime as dt
from collections import defaultdict

from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import ListView, CreateView, TemplateView

from core.crud import TenantScopedCRUDMixin
from employees.models import Employee
from .models import MeetingRoom, RoomBooking, Visitor, FacilityRequest, GatePass


class MeetingRoomIndexView(LoginRequiredMixin, TemplateView):
    template_name = "visitors/rooms.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        if tenant is None:
            return ctx
        today = dt.date.today()
        week_start = today - dt.timedelta(days=today.weekday())
        week_end = week_start + dt.timedelta(days=6)
        bookings = RoomBooking.objects.for_tenant(tenant).filter(
            start_at__date__gte=week_start, start_at__date__lte=week_end,
        ).select_related("room", "booked_by")
        # Group by date + room
        by_day = defaultdict(list)
        for b in bookings:
            by_day[b.start_at.date()].append(b)
        ctx.update({
            "page_title": "Meeting Rooms",
            "rooms": MeetingRoom.objects.for_tenant(tenant),
            "today": today,
            "week_start": week_start,
            "week_end": week_end,
            "days": [(week_start + dt.timedelta(days=i)) for i in range(7)],
            "bookings_by_day": {d: by_day.get(d, []) for d in [(week_start + dt.timedelta(days=i)) for i in range(7)]},
            "recent_bookings": bookings.order_by("-start_at")[:10],
        })
        return ctx


class RoomBookingForm(forms.ModelForm):
    class Meta:
        model = RoomBooking
        fields = ["room", "title", "start_at", "end_at", "attendees_count"]

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if tenant:
            self.fields["room"].queryset = MeetingRoom.objects.for_tenant(tenant)
        self.fields["start_at"].widget = forms.DateTimeInput(attrs={"type": "datetime-local", "class": "form-control"})
        self.fields["end_at"].widget = forms.DateTimeInput(attrs={"type": "datetime-local", "class": "form-control"})
        for f in self.fields.values():
            if "class" not in f.widget.attrs:
                f.widget.attrs.update({"class": "form-control"})


class RoomBookingCreateView(LoginRequiredMixin, CreateView):
    model = RoomBooking
    form_class = RoomBookingForm
    template_name = "generic/form.html"
    success_url = reverse_lazy("visitors:rooms")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

    def form_valid(self, form):
        tenant = self.request.tenant
        try:
            emp = Employee.objects.get(user=self.request.user, tenant=tenant)
        except Employee.DoesNotExist:
            messages.error(self.request, "Employee profile required to book a room.")
            return redirect("visitors:rooms")
        form.instance.tenant = tenant
        form.instance.booked_by = emp
        messages.success(self.request, "Room booked.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Book Meeting Room"
        ctx["list_url"] = "visitors:rooms"
        return ctx


class FacilityRequestForm(forms.ModelForm):
    class Meta:
        model = FacilityRequest
        fields = ["request_type", "description", "branch"]

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if tenant:
            from organization.models import Branch
            self.fields["branch"].queryset = Branch.objects.for_tenant(tenant).filter(is_active=True)
        for f in self.fields.values():
            if "class" not in f.widget.attrs:
                f.widget.attrs.update({"class": "form-control"})


class FacilityRequestCreateView(LoginRequiredMixin, CreateView):
    model = FacilityRequest
    form_class = FacilityRequestForm
    template_name = "generic/form.html"
    success_url = reverse_lazy("visitors:facilities")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

    def form_valid(self, form):
        tenant = self.request.tenant
        try:
            emp = Employee.objects.get(user=self.request.user, tenant=tenant)
        except Employee.DoesNotExist:
            messages.error(self.request, "Employee profile required.")
            return redirect("visitors:facilities")
        form.instance.tenant = tenant
        form.instance.requested_by = emp
        messages.success(self.request, "Facility request submitted.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "New Facility Request"
        ctx["list_url"] = "visitors:facilities"
        return ctx


class FacilityRequestsView(LoginRequiredMixin, TemplateView):
    template_name = "visitors/facilities.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        if tenant:
            ctx["requests"] = FacilityRequest.objects.for_tenant(tenant).order_by("-created_at")[:30]
        ctx["page_title"] = "Facility Requests"
        return ctx


class VisitorCheckInView(LoginRequiredMixin, View):
    """Quick visitor check-in (POST) / check-out."""
    def post(self, request, pk):
        tenant = request.tenant
        visitor = get_object_or_404(Visitor, pk=pk, tenant=tenant)
        action = request.POST.get("action")
        if action == "check_in" and not visitor.check_in:
            visitor.check_in = timezone.now()
            visitor.save()
            messages.success(request, f"{visitor.name} checked in.")
        elif action == "check_out" and visitor.check_in and not visitor.check_out:
            visitor.check_out = timezone.now()
            visitor.save()
            messages.success(request, f"{visitor.name} checked out.")
        return redirect("visitors:index")
