"""v3 smoke test — covers all new endpoints."""
import os, sys
sys.path.insert(0, "/home/z/my-project/workforce360")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "workforce360.settings")
import django
django.setup()

from django.test import Client

print("=" * 70)
print("WorkForce 360 v3 — Smoke test")
print("=" * 70)

c = Client()
c.login(username="hr", password="hr123")

paths = [
    # Existing v2 paths
    "/dashboard/", "/employees/", "/employees/lifecycle/",
    "/attendance/", "/attendance/punch/", "/attendance/biometric/",
    "/attendance/biometric/add/",
    "/leaves/", "/payroll/", "/payroll/extras/",
    "/tasks/", "/organization/",
    "/shifts/", "/assets/", "/assets/request/",
    "/training/", "/training/assessments/",
    "/grievances/", "/visitors/", "/visitors/rooms/", "/visitors/facilities/",
    "/documents/", "/compliance/", "/contractors/",
    "/performance/", "/workflows/", "/communication/",
    "/communication/inbox/", "/communication/compose/",
    "/ai/", "/ai/tools/", "/ai/anomalies/",
    "/reports/",
    # v3 new paths
    "/recruitment/onboarding/",
    "/documents/create/",
    # PDF + CSV export
    "/reports/headcount/?format=pdf",
    "/reports/payroll/?format=pdf",
    "/reports/headcount/?format=csv",
    # API
    "/api/v1/employees/", "/api/v1/employees/me/",
    # Billing
    "/billing/", "/billing/invoices/",
]

errors = 0
for path in paths:
    r = c.get(path, follow=False)
    flag = "OK " if r.status_code in (200, 301, 302) else "!! "
    if flag == "!! ":
        errors += 1
        print(f"  {flag} {path:50s} {r.status_code}")
    else:
        print(f"  {flag} {path:50s} {r.status_code}")

print(f"\nTotal: {len(paths)} paths, errors: {errors}")
print("=" * 70)
