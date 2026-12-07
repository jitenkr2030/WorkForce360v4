"""Documents views — CRUD + template engine + generation."""
from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, TemplateView

from core.crud import TenantScopedCRUDMixin, export_queryset_csv
from employees.models import Employee
from .models import DocumentTemplate, GeneratedDocument
from .engine import generate_document, seed_default_document_templates


class DocumentsIndexView(LoginRequiredMixin, TemplateView):
    template_name = "documents/index.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        if tenant is None:
            return ctx
        seed_default_document_templates(tenant)
        ctx.update({
            "page_title": "Documents",
            "templates": DocumentTemplate.objects.for_tenant(tenant).filter(is_active=True),
            "recent_docs": GeneratedDocument.objects.for_tenant(tenant).select_related(
                "employee", "template",
            ).order_by("-generated_at")[:15],
        })
        return ctx


class DocumentTemplateListView(LoginRequiredMixin, ListView):
    template_name = "documents/list.html"
    context_object_name = "objects"
    paginate_by = 25

    def get_queryset(self):
        tenant = self.request.tenant
        if tenant is None:
            return DocumentTemplate.objects.none()
        return DocumentTemplate.objects.for_tenant(tenant)


class DocumentTemplateForm(forms.ModelForm):
    class Meta:
        model = DocumentTemplate
        fields = ["name", "code", "description", "template_body",
                  "applicable_to_employee_types", "is_active"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            if "class" not in f.widget.attrs:
                f.widget.attrs.update({"class": "form-control"})


class DocumentTemplateCreateView(TenantScopedCRUDMixin, CreateView):
    model = DocumentTemplate
    form_class = DocumentTemplateForm
    template_name = "generic/form.html"
    success_url = reverse_lazy("documents:index")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "New Document Template"
        ctx["list_url"] = "documents:index"
        return ctx


class DocumentTemplateDetailView(LoginRequiredMixin, DetailView):
    template_name = "documents/detail.html"
    context_object_name = "obj"

    def get_queryset(self):
        return DocumentTemplate.objects.for_tenant(self.request.tenant)


class DocumentTemplateUpdateView(TenantScopedCRUDMixin, UpdateView):
    model = DocumentTemplate
    form_class = DocumentTemplateForm
    template_name = "generic/form.html"
    success_url = reverse_lazy("documents:index")

    def get_queryset(self):
        return DocumentTemplate.objects.for_tenant(self.request.tenant)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Edit Template"
        ctx["list_url"] = "documents:index"
        return ctx


class DocumentTemplateDeleteView(TenantScopedCRUDMixin, DeleteView):
    model = DocumentTemplate
    template_name = "generic/confirm_delete.html"
    success_url = reverse_lazy("documents:index")

    def get_queryset(self):
        return DocumentTemplate.objects.for_tenant(self.request.tenant)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Delete Template"
        ctx["back_url"] = "documents:index"
        ctx["list_url"] = "documents:index"
        return ctx


def export_documents(request):
    if not request.user.is_authenticated:
        from django.http import HttpResponse
        return HttpResponse(status=401)
    tenant = request.tenant
    qs = DocumentTemplate.objects.for_tenant(tenant) if tenant else DocumentTemplate.objects.none()
    return export_queryset_csv(
        qs, fields=[("name","Name"), ("code","Code"), ("is_active","Active")],
        filename="documents.csv",
    )


# Generation views

class GenerateDocumentView(LoginRequiredMixin, View):
    def get(self, request, pk):
        tenant = request.tenant
        template = get_object_or_404(DocumentTemplate, pk=pk, tenant=tenant)
        employees = Employee.objects.for_tenant(tenant).filter(is_active=True)
        return render(request, "documents/generate.html", {
            "template": template,
            "employees": employees,
        })

    def post(self, request, pk):
        tenant = request.tenant
        template = get_object_or_404(DocumentTemplate, pk=pk, tenant=tenant)
        emp_id = request.POST.get("employee")
        emp = get_object_or_404(Employee, pk=emp_id, tenant=tenant)
        doc = generate_document(tenant, emp, template, generated_by=request.user)
        messages.success(request, f"Document '{doc.name}' generated.")
        return redirect("documents:generated_detail", pk=doc.id)


class GeneratedDetailView(LoginRequiredMixin, DetailView):
    template_name = "documents/generated_detail.html"
    context_object_name = "doc"

    def get_queryset(self):
        return GeneratedDocument.objects.for_tenant(self.request.tenant).select_related(
            "employee", "template",
        )
