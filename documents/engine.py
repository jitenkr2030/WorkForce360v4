"""
Document template engine.

Uses Django's template language to render offer letters, experience letters,
salary certificates, etc. from stored templates with employee data.
"""
from django.template import Template, Context
from django.http import HttpResponse

from documents.models import DocumentTemplate, GeneratedDocument


def render_template_string(body, context_dict):
    """Render a Django template string with the given context."""
    tmpl = Template(body)
    return tmpl.render(Context(context_dict))


def generate_document(tenant, employee, template, generated_by=None):
    """
    Generate a document from a template + employee data.
    Returns the GeneratedDocument instance.
    """
    ctx = {
        "employee": employee,
        "employee_name": employee.full_name,
        "employee_code": employee.employee_code,
        "designation": employee.designation.name if employee.designation_id else "",
        "department": employee.department.name if employee.department_id else "",
        "branch": employee.branch.name if employee.branch_id else "",
        "joining_date": employee.joining_date,
        "confirmation_date": employee.confirmation_date,
        "exit_date": employee.exit_date,
        "monthly_basic": 0,
        "annual_ctc": 0,
        "pan": employee.pan,
        "aadhaar": employee.aadhaar,
        "uan": employee.uan,
        "pf_number": employee.pf_number,
        "bank_name": employee.bank_name,
        "bank_account_number": employee.bank_account_number,
        "tenant_name": tenant.name,
        "tenant_address": tenant.address,
        "today": __import__("datetime").date.today(),
    }

    # Try to get salary info
    try:
        ess = employee.salary_structures.filter(effective_to__isnull=True).order_by("-effective_from").first()
        if ess:
            ctx["monthly_basic"] = float(ess.monthly_basic)
            ctx["annual_ctc"] = float(ess.monthly_basic) * 12
    except Exception:
        pass

    rendered = render_template_string(template.template_body, ctx)
    doc = GeneratedDocument.objects.create(
        tenant=tenant,
        employee=employee,
        template=template,
        name=f"{template.name} — {employee.full_name}",
        body=rendered,
        generated_by=generated_by,
    )
    return doc


# Default templates that get seeded
DEFAULT_DOCUMENT_TEMPLATES = [
    {
        "name": "Offer Letter",
        "code": "OFFER",
        "description": "Standard employment offer letter",
        "template_body": """{{ tenant_name }}
{{ tenant_address }}

Date: {{ today|date:"d F Y" }}

To,
{{ employee_name }}

Subject: Offer of Employment

Dear {{ employee_name }},

We are pleased to offer you the position of {{ designation }} in the {{ department }} department at {{ tenant_name }}, effective {{ joining_date|date:"d F Y" }}.

Your annual CTC will be Rs. {{ annual_ctc|floatformat:0 }}. Please find the detailed compensation breakdown attached.

Please sign and return this letter within 7 days to confirm your acceptance.

Sincerely,
HR Team
{{ tenant_name }}
""",
    },
    {
        "name": "Experience Letter",
        "code": "EXP",
        "description": "Issued at exit",
        "template_body": """{{ tenant_name }}
{{ tenant_address }}

TO WHOM IT MAY CONCERN

This is to certify that {{ employee_name }} (Employee Code: {{ employee_code }}) was employed with {{ tenant_name }} as {{ designation }} in the {{ department }} department from {{ joining_date|date:"d F Y" }} to {{ exit_date|date:"d F Y" }}.

During this period, we found {{ employee_name }} to be diligent, sincere, and a valuable contributor to the organization.

We wish {{ employee_name }} all the best in future endeavors.

For {{ tenant_name }}

Authorized Signatory
Date: {{ today|date:"d F Y" }}
""",
    },
    {
        "name": "Salary Certificate",
        "code": "SALCERT",
        "description": "Proof of salary for visa/loan applications",
        "template_body": """{{ tenant_name }}
{{ tenant_address }}

SALARY CERTIFICATE

This is to certify that {{ employee_name }} (Employee Code: {{ employee_code }}, PAN: {{ pan|default:"—" }}) is employed with {{ tenant_name }} as {{ designation }} since {{ joining_date|date:"d F Y" }}.

The current monthly basic salary is Rs. {{ monthly_basic|floatformat:0 }} (Annual CTC Rs. {{ annual_ctc|floatformat:0 }}).

This certificate is issued on the employee's request and is valid for 90 days from the date of issue.

For {{ tenant_name }}

HR Manager
Date: {{ today|date:"d F Y" }}
""",
    },
    {
        "name": "Promotion Letter",
        "code": "PROMO",
        "description": "Issued on promotion",
        "template_body": """{{ tenant_name }}

Date: {{ today|date:"d F Y" }}

To,
{{ employee_name }}
Employee Code: {{ employee_code }}

Subject: Promotion

Dear {{ employee_name }},

We are delighted to inform you that you have been promoted to the role of {{ designation }} in the {{ department }} department, effective {{ today|date:"d F Y" }}.

This promotion is in recognition of your contributions and we look forward to your continued growth with us.

Congratulations!

For {{ tenant_name }}
HR Team
""",
    },
    {
        "name": "Warning Letter",
        "code": "WARN",
        "description": "Disciplinary warning",
        "template_body": """{{ tenant_name }}

Date: {{ today|date:"d F Y" }}

To,
{{ employee_name }}
Employee Code: {{ employee_code }}

Subject: Warning Letter

Dear {{ employee_name }},

This letter serves as a formal warning regarding [state the specific issue]. This behaviour is contrary to company policy and we expect immediate improvement.

Please treat this as a final warning. Further instances will lead to strict disciplinary action.

For {{ tenant_name }}
HR Manager
""",
    },
]


def seed_default_document_templates(tenant):
    for tpl in DEFAULT_DOCUMENT_TEMPLATES:
        DocumentTemplate.objects.get_or_create(
            tenant=tenant, code=tpl["code"],
            defaults={
                "name": tpl["name"],
                "description": tpl["description"],
                "template_body": tpl["template_body"],
            },
        )
