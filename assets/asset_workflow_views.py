"""Asset allocation workflow — request/approve/assign/return."""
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
from .models import Asset, AssetAssignment, AssetCategory


class AssetRequestForm(forms.Form):
    """Employee requests an asset (creates an AssetAssignment pending approval)."""
    asset = forms.ModelChoiceField(queryset=Asset.objects.none())
    notes = forms.CharField(widget=forms.Textarea(attrs={"class": "form-control", "rows": 3}), required=False)


class AssetRequestView(LoginRequiredMixin, TemplateView):
    template_name = "assets/request.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        if tenant:
            ctx["available_assets"] = Asset.objects.for_tenant(tenant).filter(status="in_stock")
            ctx["my_assignments"] = AssetAssignment.objects.for_tenant(tenant).filter(
                employee__user=self.request.user, returned_at__isnull=True,
            ).select_related("asset")
        return ctx

    def post(self, request, *args, **kwargs):
        tenant = request.tenant
        try:
            employee = Employee.objects.get(user=request.user, tenant=tenant)
        except Employee.DoesNotExist:
            messages.error(request, "Your user is not linked to an employee record.")
            return redirect("assets:request")

        asset_id = request.POST.get("asset")
        asset = get_object_or_404(Asset, pk=asset_id, tenant=tenant, status="in_stock")

        assignment = AssetAssignment.objects.create(
            tenant=tenant,
            employee=employee,
            asset=asset,
            assigned_at=timezone.now(),
            condition_at_assignment="good",
            notes=request.POST.get("notes", ""),
        )

        # Try to start workflow (asset_request entity_type exists in registry)
        try:
            from workflows.services import start_workflow
            start_workflow(
                tenant=tenant,
                entity_type="asset_request",
                entity=assignment,
                requested_by=request.user,
                summary=f"Asset request: {asset.name} for {employee.full_name}",
            )
            messages.success(request, "Asset requested. Routed for approval.")
        except Exception:
            # Auto-approve if no workflow configured
            asset.status = "allocated"
            asset.save()
            messages.success(request, "Asset allocated.")

        return redirect("assets:request")


class ApproveAssetAssignmentView(LoginRequiredMixin, View):
    """Approve an asset assignment — sets asset status to allocated."""
    def post(self, request, pk):
        tenant = request.tenant
        assignment = get_object_or_404(AssetAssignment, pk=pk, tenant=tenant)
        assignment.asset.status = "allocated"
        assignment.asset.save()
        messages.success(request, f"Asset approved for {assignment.employee.full_name}.")
        return redirect("assets:index")


class ReturnAssetView(LoginRequiredMixin, View):
    """Mark an asset as returned."""
    def post(self, request, pk):
        tenant = request.tenant
        assignment = get_object_or_404(AssetAssignment, pk=pk, tenant=tenant)
        assignment.returned_at = timezone.now().date()
        assignment.condition_at_return = request.POST.get("condition", "good")
        assignment.save()
        assignment.asset.status = "in_stock"
        assignment.asset.save()
        messages.success(request, "Asset returned to stock.")
        return redirect("assets:request")
