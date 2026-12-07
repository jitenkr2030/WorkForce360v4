"""v4 smoke test — comprehensive coverage of all features."""
import os, sys
sys.path.insert(0, "/home/z/my-project/workforce360")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "workforce360.settings")
import django
django.setup()

from django.test import Client

print("=" * 70)
print("WorkForce 360 v4 — Final Smoke Test")
print("=" * 70)

# Test all roles
USERS = [
    ("admin", "admin", "super admin"),
    ("owner", "owner123", "org owner"),
    ("hr", "hr123", "hr admin"),
    ("vikram", "vikram123", "manager"),
    ("arjun", "arjun123", "employee"),
]

print("\n[1] Role-based login + dashboard routing")
for username, pw, role in USERS:
    c = Client()
    ok = c.login(username=username, password=pw)
    if not ok:
        print(f"  [{role:12s}] {username:8s} FAILED")
        continue
    r = c.get("/dashboard/", follow=True)
    print(f"  [{role:12s}] {username:8s} OK -> {r.request['PATH_INFO']}")

# Comprehensive URL coverage as HR
c = Client()
c.login(username="hr", password="hr123")
print("\n[2] Module URLs (HR role)")

paths = [
    # Dashboards
    "/dashboard/", "/dashboard/super-admin/", "/dashboard/owner/",
    "/dashboard/hr/", "/dashboard/manager/", "/dashboard/employee/",
    # Core
    "/htmx/features/",   # NEW in v4
    "/htmx/ping/",
    # Employees + lifecycle
    "/employees/", "/employees/create/", "/employees/1/",
    "/employees/lifecycle/",
    # Attendance + biometric
    "/attendance/", "/attendance/punch/",
    "/attendance/biometric/", "/attendance/biometric/add/",
    # Leaves
    "/leaves/", "/leaves/create/",
    # Payroll + extras
    "/payroll/", "/payroll/run/", "/payroll/extras/",
    "/payroll/extras/advance/", "/payroll/extras/reimbursement/",
    "/payroll/payslip/1/",
    "/payroll/payslip/1/?format=pdf",
    # Tasks
    "/tasks/", "/tasks/create/", "/tasks/1/",
    # Organization
    "/organization/",
    # Scaffolded (full CRUD)
    "/shifts/", "/shifts/create/",
    "/assets/", "/assets/create/", "/assets/request/",
    "/training/", "/training/create/", "/training/assessments/",
    "/grievances/", "/grievances/create/",
    "/visitors/", "/visitors/create/", "/visitors/rooms/", "/visitors/facilities/",
    "/documents/", "/documents/create/",
    "/compliance/", "/compliance/create/",
    "/contractors/", "/contractors/create/",
    # Performance
    "/performance/", "/performance/kpi/create/", "/performance/review/create/",
    # Workflows
    "/workflows/", "/workflows/create/",
    # Communication
    "/communication/", "/communication/create/",
    "/communication/inbox/", "/communication/compose/",
    # AI
    "/ai/", "/ai/tools/", "/ai/anomalies/",
    # Reports + exports
    "/reports/",
    "/reports/headcount/", "/reports/headcount/?format=csv", "/reports/headcount/?format=pdf",
    "/reports/attendance/", "/reports/attendance/?format=csv",
    "/reports/leaves/", "/reports/leaves/?format=pdf",
    "/reports/payroll/", "/reports/payroll/?format=csv", "/reports/payroll/?format=pdf",
    "/reports/turnover/", "/reports/expenses/", "/reports/recruitment/", "/reports/overtime/",
    # Billing
    "/billing/", "/billing/invoices/",
    # Recruitment + onboarding
    "/recruitment/", "/recruitment/create/",
    "/recruitment/onboarding/",
    # Expenses
    "/expenses/", "/expenses/create/",
    # Notifications
    "/notifications/",
    # Portal
    "/portal/",
    # API
    "/api/v1/", "/api/v1/employees/", "/api/v1/departments/",
    "/api/v1/branches/", "/api/v1/attendance/", "/api/v1/leave-types/",
    "/api/v1/leave-applications/", "/api/v1/payslips/", "/api/v1/tasks/",
    "/api/v1/employees/me/",
]

errors = 0
for path in paths:
    r = c.get(path, follow=False)
    flag = "OK " if r.status_code in (200, 301, 302) else "!! "
    if flag == "!! ":
        errors += 1
    print(f"  {flag} {path:50s} {r.status_code}")

# Employee role tests
c2 = Client()
c2.login(username="arjun", password="arjun123")
print("\n[3] Employee role")
for path in ["/dashboard/", "/portal/", "/attendance/punch/", "/leaves/create/",
             "/expenses/create/", "/communication/", "/communication/inbox/",
             "/communication/compose/", "/ai/", "/ai/tools/", "/ai/anomalies/",
             "/reports/", "/htmx/features/"]:
    r = c2.get(path, follow=False)
    flag = "OK " if r.status_code in (200, 301, 302) else "!! "
    if flag == "!! ":
        errors += 1
    print(f"  {flag} {path:40s} {r.status_code}")

# Anonymous endpoint tests (webhooks)
print("\n[4] Anonymous webhook endpoints")
from django.test import Client as TestClient
anon = TestClient()
# Biometric webhook (no auth, CSRF-exempt)
r = anon.post("/attendance/biometric/punch/",
              data='{"api_key":"invalid","biometric_user_id":"123","punch_time":"2026-01-01T09:00:00"}',
              content_type="application/json")
flag = "OK " if r.status_code == 403 else "!! "  # 403 = correct (invalid key)
print(f"  {flag} POST /attendance/biometric/punch/ (invalid key)  {r.status_code}")
if r.status_code != 403:
    errors += 1

# Razorpay webhook (no auth, CSRF-exempt)
r = anon.post("/billing/webhook/", data="{}", content_type="application/json")
flag = "OK " if r.status_code == 200 else "!! "
print(f"  {flag} POST /billing/webhook/ (empty body)             {r.status_code}")
if r.status_code != 200:
    errors += 1

print("\n" + "=" * 70)
print(f"Total paths tested: {len(paths) + 13 + 2}")
print(f"Errors: {errors}")
print("=" * 70)
