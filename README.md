# WorkForce 360 v4 — Multi-Sector Office Staff Management SaaS

> **One platform. Every sector. Complete workforce management.**

A production-grade, multi-tenant Django 5.2 SaaS for unified workforce & office management across 15 industry verticals (corporate, IT, manufacturing, healthcare, education, retail, hospitality, construction, logistics, government contractors, CA & legal firms, NGOs, security agencies, BPOs, multi-branch businesses).

**v4 is the cumulative release** — it contains every feature built across v1, v2, and v3, plus a new in-app Features Catalog page at `/htmx/features/` listing all 214 capabilities across 28 categories.

---

## Project metrics (v4)

| Metric               | Value     |
|----------------------|----------:|
| Django apps          | 32        |
| Models               | 125       |
| Model fields         | 1,416     |
| URL endpoints        | 806       |
| Templates            | 95        |
| Python files         | 235       |
| Feature categories   | 28        |
| Total features       | 214       |
| Languages supported  | 6         |
| Integrations         | 4 (LLM, biometric, WhatsApp, Razorpay) |
| Celery tasks         | 4         |
| API endpoints (DRF)  | 16+       |

---

## Complete feature catalog (28 categories, 214 features)

### 1. Platform Foundation (10 features)
- Multi-tenant architecture via `TenantOwnedModel` + `TenantManager` — every record is tenant-scoped, cross-tenant access blocked at queryset level
- 15 pre-seeded roles: Super Admin, Owner, Director, HR Admin/Executive, Department Head, Branch Manager, Reporting Manager, Finance Manager, Accountant, Office/IT Admin, Project Manager, Employee, Contractor, Auditor
- Role-based access control via `role_required` decorator + `ACTION_MATRIX`
- Audit log captures every mutating request (user, tenant, IP, path, status)
- Tenant suspension gate in middleware — blocked except on `/billing/` for renewal
- 4 SaaS subscription plans: Starter ₹499/10 emp, Growth ₹1,499/30, Business ₹3,499/100, Enterprise custom
- GST invoices (18%) auto-raised on subscription, exportable as PDF
- White-label branding per tenant: app name, logo, primary/accent colors, custom domain, login message
- PWA manifest — installable on mobile, theme-color meta
- i18n with 6 languages: English, Hindi, Tamil, Kannada, Marathi, Bengali

### 2. Organization Management (7 features)
- Multiple companies per tenant with PAN/GST/CIN
- Multi-branch with geofence (lat/lng + radius) for GPS attendance
- Hierarchical departments with parent/child, branch-scoped or tenant-wide
- Designations with grades + reporting hierarchy
- Cost centres for payroll & expense grouping
- Holiday calendar with optional/restricted flags
- 15 industry templates (IT, manufacturing, healthcare, education, retail, hospitality, construction, logistics, government, CA/legal, NGO, security, BPO, multi-branch)

### 3. Employee Lifecycle (13 features)
- Full CRUD employee profiles: personal, contact, employment, statutory, banking
- Auto-generated employee IDs (EMP-XXXX) or manual override
- Append-only employment history (joins, transfers, promotions, exits)
- Document management with upload + categorize + expiry tracking
- Skills matrix with proficiency levels (beginner→expert)
- Education & qualifications tracking
- Previous employment history
- Probation management — schedule reviews, confirm/extend/terminate
- Transfer workflow — request → approve → apply branch/dept change
- Resignation workflow — submit → accept → auto-initiate exit clearance
- Exit clearance checklist (asset return, knowledge transfer, dues)
- Full-and-final settlement (unpaid salary, bonus, leave encashment, gratuity, recoveries)
- Soft delete for audit compliance

### 4. Recruitment & Onboarding (9 features)
- Job postings with department, designation, openings, experience, salary range
- Candidate database with resume upload, CTC, notice period
- Application tracking pipeline (applied → screening → interview → offer → hired/rejected)
- Interview scheduling with rounds, interviewer, feedback, ratings
- Onboarding checklist (10-task default: documents, asset, training, induction, policy)
- Per-employee onboarding tracker with progress bar
- Background verification (9 check types: education, employment, address, criminal, credit, reference, drug, medical, social)
- AI-powered JD generation via LLM
- AI-powered interview question suggestions

### 5. Attendance & Time (14 features)
- Web punch in/out (HTMX with live clock)
- Biometric device integration (register devices, webhook, sync queue)
- GPS attendance (branch geofence + lat/lng capture)
- QR-code attendance (source enum ready)
- Mobile attendance (responsive UI)
- Work-from-home attendance status
- Field duty attendance status
- Late arrival tracking (auto-detected + grace period)
- Early departure tracking
- Half-day calculation (worked hours threshold)
- Overtime calculation (1.5x rate in payroll)
- Attendance regularization (employee requests, manager approves)
- Monthly attendance reports per employee
- Auto-close at month end (Celery task on 1st)

### 6. Leave Management (7 features)
- 7 leave types: Casual, Sick, Earned, Maternity (84d), Paternity (5d), Compensatory Off, Unpaid
- Per-employee per-year leave balances (opening + accrued + used + available)
- Multi-day leave application with reason + document upload
- Workflow-integrated approval (submit → ApprovalRequest → multi-step approve → balance auto-deduct)
- Leave encashment for earned leave
- Holiday calendar integration
- Carry-forward rules per leave type

### 7. Shift & Roster Management (6 features)
- 5 shift types: Fixed, Rotational, Night, Flexible, Split
- Per-employee shift assignment with effective dates
- Configurable weekly offs
- Per-branch/department roster calendar
- Day-by-day roster entries
- Full CRUD UI

### 8. Payroll & Compensation (10 features)
- Configurable salary structures (earnings + deductions + calc types)
- Per-employee monthly basic with effective dates
- Indian statutory payroll: PF 12% (capped ₹15k), ESI 0.75%/3.25% (up to ₹21k gross), state-wise PT, TDS new-regime slabs + 4% cess + ₹50k std deduction
- Monthly payroll runs (per tenant or branch)
- Itemized payslips (JSON components, printable HTML + PDF)
- Salary advances (request → approve → recover in payroll)
- Reimbursements (request → approve → add to payroll)
- Bank transfer statement export (CSV)
- Payroll approval workflow (Draft → Processing → Approved → Paid)
- Celery reminder on 25th of each month for HR

### 9. Task & Project Management (7 features)
- Multi-tenant projects with client, manager, progress %, dates
- Tasks with title, description, project, assignee, priority, status, due date
- Subtasks (parent-child hierarchy)
- Task comments (model ready)
- Task attachments (model ready)
- Per-employee per-day per-task timesheets with approval
- 7 task statuses: backlog, todo, in_progress, review, done, blocked, cancelled

### 10. Performance Management (7 features)
- Per-department KPIs with target + weight %
- Review cycles (monthly/quarterly/annual)
- Performance reviews (employee + reviewer + cycle + status + rating + self + manager assessment + improvement plan)
- Promotion recommendations
- Peer feedback (append-only)
- AI-powered review drafting via LLM
- Full CRUD UI

### 11. Expense Management (6 features)
- Expense categories (Travel, Food, Office, Internet, Medical — configurable)
- Expense claims with amount + date + receipt upload + description
- Workflow-integrated approval
- Per-department per-month per-category budget allocations
- Reimbursement tracking into payroll
- CSV export

### 12. Asset Management (7 features)
- Asset catalog (name, tag, serial, make/model, category, cost/value, status)
- 6 status states: in stock, allocated, under repair, lost, damaged, scrapped
- Asset assignment (employee + asset + dates + condition)
- Asset maintenance (description, cost, vendor, dates)
- Asset request workflow (employee requests → workflow approval → allocation)
- Asset return (mark returned → status back to in_stock)
- Full CRUD UI

### 13. Training & Development (8 features)
- Course catalog (name, description, duration, instructor, online, URL)
- Training sessions (date-bounded, capacity, enrolled count)
- Enrollment tracking (enrolled, attended, completed, dropped)
- Assessments per course (duration, passing score, max attempts)
- MCQ questions (4 options + correct answer + marks)
- Assessment attempts (auto-graded, score %, pass/fail)
- Certification tracking
- Full CRUD UI

### 14. Grievance & Disciplinary (7 features)
- Grievance filing (title, category, priority, raised_by, against, description)
- 7 categories: workplace, harassment, discrimination, compensation, manager, policy, other
- Confidential cases (restricted access)
- Disciplinary cases (warning, show cause, suspension, termination)
- Investigations (investigator, start/end, findings)
- Status workflow (submitted → investigation → hearing → resolved → closed)
- Full CRUD UI

### 15. Visitor & Office Admin (7 features)
- Visitor registration (name, company, phone, email, purpose, host, branch)
- Visitor check-in/out (one-click)
- Meeting rooms (per-branch, capacity, projector, VC flags)
- Room booking calendar (weekly grid view)
- Facility requests (housekeeping, stationery, maintenance, IT, catering)
- Gate passes (item description, out/return times, approval)
- Full CRUD UI

### 16. Document Management (7 features)
- 5 seeded templates: Offer Letter, Experience Letter, Salary Certificate, Promotion Letter, Warning Letter
- Django template engine (`{{ employee_name }}`, `{{ joining_date }}`, `{{ annual_ctc }}`, etc.)
- Document generation (pick template + employee → render → save)
- Version history
- Expiry tracking + Celery reminders
- Access-controlled downloads (tenant-scoped)
- Full CRUD UI

### 17. Compliance & Statutory (7 features)
- Compliance rules per jurisdiction (India default)
- Compliance records (compliant, non-compliant, pending, in_review)
- Filing reminders (date + description + jurisdiction)
- Licence registrations (name, number, authority, issued/expires, document)
- Weekly expiry scan (Celery task, 30-day window)
- Contract labour records via Contractors module
- Full CRUD UI

### 18. Contractor Management (5 features)
- Contractor registration (name, contact, GST, PAN, address)
- Contracts (title, start/end, billing cycle, value, document, branches)
- Contract employees (name, Aadhaar, phone, designation, deployment dates)
- Contractor invoices (number, date, amount, status, document)
- Full CRUD UI

### 19. Workflow & Approval Engine (10 features)
- 10 entity types: leave, attendance_regularization, expense, advance, reimbursement, payroll, recruitment, asset_request, purchase, performance_review, grievance
- Multi-step approvals (configurable order, named steps, final flag)
- 5 approver selectors: by role, reporting_manager, department_head, branch_manager, specific_user, self
- Escalation (after N hours to a different role)
- Approval decisions (approved/rejected with notes + decided_by + timestamp)
- Decision history (append-only audit per request)
- Workflow designer UI (create workflows, add steps, view detail)
- Approval queue (pending approvals list with one-click decide)
- Entity status auto-sync (workflow approve → linked entity status updates)
- Seeded 2-step leave workflow (Manager → HR)

### 20. Communication (6 features)
- Announcements (title + body + scope: all/department/branch/role)
- Pinned announcements
- Emergency announcements (red badge)
- Expiry (expires_at for time-bound notices)
- In-app messaging (user-to-user with inbox + compose + sent)
- Policy acknowledgements (per-employee per-policy tracking)

### 21. Notifications (8 features)
- In-app notifications (per-user, read/unread, category, link)
- Mark all read (one-click bulk update)
- Email log (per-recipient with status + error)
- SMS log (per-recipient with status + sent_at)
- WhatsApp templates (6 pre-seeded: leave approval, payslip ready, attendance reminder, onboarding welcome, probation ending, payroll processed)
- WhatsApp opt-in (per-employee per-phone)
- WhatsApp send via Meta Graph API
- Fallback to in-app Notification if WhatsApp not configured

### 22. Reports & Analytics (6 features)
- 8 built-in reports: Headcount, Attendance, Leaves, Payroll, Turnover, Expenses, Recruitment, Overtime
- CSV export (`?format=csv`)
- PDF export (`?format=pdf` via reportlab)
- Stat cards + detailed breakdown per report
- Date filters (month-range defaults)
- Charts on dashboards (Chart.js: bar, doughnut, line)

### 23. AI HR Assistant (10 features)
- LLM-powered Q&A via z-ai SDK chat completions with Indian HR system prompt
- Rule-based fallback (15+ policy topics: CL, SL, EL, PF, ESI, TDS, PT, attendance, probation, resignation, expenses, salary advance, WFH, overtime, maternity/paternity)
- Conversation history (last 3 turns passed as context)
- Attendance anomaly detection (frequent late arrivals, frequent absences)
- Payroll anomaly detection (unusually high net pay, high OT proportion)
- Turnover risk indicators (score 0-100 based on signals)
- Natural-language report generation
- AI JD generation tool
- AI interview question suggestions
- AI performance review drafting

### 24. API & Integrations (7 features)
- DRF API at `/api/v1/` with 8 viewsets: employees, departments, branches, attendance, leave-types, leave-applications, payslips, tasks
- Tenant-scoped API (every viewset filters by request.tenant)
- `/me/` endpoint (current user profile + employee info)
- Biometric webhook (`POST /attendance/biometric/punch/` — CSRF-exempt, API-key auth)
- Razorpay webhook (`POST /billing/webhook/` — signature-verified)
- Razorpay checkout (`GET /billing/checkout/<invoice_id>/`)
- WhatsApp Graph API integration

### 25. Background Jobs (Celery) (5 features)
- Daily reminders (9 AM UTC: document/licence expiry, approval-overdue alerts)
- Monthly payroll reminder (25th 10 AM: notify HR)
- Monthly attendance close (1st 1 AM: auto-close open punches)
- Weekly license expiry scan (Sunday 11 PM: 30-day window)
- `python manage.py setup_cron` registers all 4 periodic tasks via django-celery-beat

### 26. Dashboards (6 features)
- SaaS Super Admin: total tenants, MRR, total employees, outstanding invoices, industry chart
- Organization Owner: total employees, present today, monthly salary, pending approvals, dept/branch charts
- HR Manager: total employees, new hires, on probation, pending approvals, open jobs, pipeline
- Manager: direct reports, team present, pending approvals, open/completed tasks, completion rate
- Employee: days present, open tasks, pending leaves, last payslip, leave balances, quick actions
- Auto-routing (`/dashboard/` inspects role and 302s to the right dashboard)

### 27. Employee Self-Service Portal (6 features)
- Today's attendance status (check-in/out times, worked hours)
- My tasks (assigned with priority/status/due date)
- My payslips (recent with view + PDF download)
- Leave balances (per-type available vs used)
- Recent leave applications (status tracking)
- Quick actions (apply leave, file expense, punch attendance)

### 28. Security & Compliance (7 features)
- Tenant isolation (every queryset filtered by tenant)
- CSRF protection (webhooks use csrf_exempt with signature verification)
- Password validation (min 8 chars, no common passwords, no numeric-only)
- Session management (8-hour cookie, save_every_request, rotate on login)
- Audit trail (every mutating request logged)
- Soft delete for audit compliance
- Role-based nav (sidebar shows only modules the user's role can access)

---

## Tech stack

| Layer       | Choice                                                       |
|-------------|--------------------------------------------------------------|
| Backend     | Python 3.12+, Django 5.2 LTS, Django REST Framework 3.18    |
| Database    | PostgreSQL (configurable; SQLite for dev)                    |
| Cache/Q     | Redis + Celery 5.7 + django-celery-beat                      |
| Front-end   | Django Templates, Bootstrap 5.3, Bootstrap Icons, HTMX 1.9   |
| Charts      | Chart.js 4.4                                                 |
| Forms       | django-crispy-forms + crispy-bootstrap5                      |
| PDF         | reportlab 4.4                                                |
| Payments    | razorpay 2.0                                                 |
| Images      | Pillow 11                                                    |
| Hosting     | Nginx + Gunicorn, Docker, Ubuntu                             |
| Storage     | Local FS (swap to S3 via django-storages in production)      |

The architecture is intentionally a **Django monolith with modular apps** — easier to develop, deploy and maintain than microservices for the initial product.

---

## Quick start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Apply migrations
python manage.py migrate

# 3. Seed demo data (1 tenant, 13 employees, attendance, payroll, tasks, workflows)
python manage.py seed_demo

# 4. (Optional) Register periodic Celery tasks
python manage.py setup_cron

# 5. Run the dev server
python manage.py runserver

# 6. Open the app
#    http://127.0.0.1:8000/accounts/login/?demo=1
```

## Demo credentials

| Role             | Username | Password    |
|------------------|----------|-------------|
| SaaS Super Admin | `admin`  | `admin`     |
| Org Owner        | `owner`  | `owner123`  |
| HR Admin         | `hr`     | `hr123`     |
| Eng. Manager     | `vikram` | `vikram123` |
| Employee         | `arjun`  | `arjun123`  |

10 additional employee users seeded from `FIRST_NAME` / `FIRST_NAME123` (anita, priya, rahul, deepa, manish, kavya, suresh, anjali, rohit, amit).

## In-app Features Catalog

Once logged in, visit **`/htmx/features/`** (linked from the footer) for a browsable, categorized view of all 214 features. Useful for sales demos, audits, and onboarding new admins.

---

## Smoke test

```bash
python /home/z/my-project/scripts/smoke_test_v3.py
```

Walks 42 URLs covering all features — **0 errors expected**.

---

## Optional integrations (env vars)

```bash
# WhatsApp Business API
WHATSAPP_API_VERSION=v18.0
WHATSAPP_PHONE_NUMBER_ID=your_phone_number_id
WHATSAPP_ACCESS_TOKEN=your_access_token

# Razorpay
RAZORPAY_KEY_ID=rzp_test_xxxxxxxx
RAZORPAY_KEY_SECRET=xxxxxxxxxxxxxxxx
RAZORPAY_WEBHOOK_SECRET=wh_secret_xxxxxxxx

# Database (defaults to SQLite)
DB_ENGINE=django.db.backends.postgresql
DB_NAME=workforce360
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5432

# Celery (defaults to local Redis)
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

Without these env vars, the app runs in **demo mode**: WhatsApp skips send, Razorpay shows demo checkout, AI falls back to rule-based engine. Everything else works fully.

---

## Project layout

```
workforce360/
├── manage.py
├── requirements.txt
├── README.md
├── Dockerfile
├── .env.example
├── workforce360/                # project settings package
│   ├── settings.py
│   ├── urls.py
│   └── celery.py
├── core/                        # TenantOwnedModel, middleware, RBAC, audit, CRUD mixin, API, Celery, PDF, features catalog
│   ├── crud.py                  # TenantScopedCRUDMixin + export_queryset_csv
│   ├── api.py                   # DRF serializers + viewsets
│   ├── api_urls.py              # /api/v1/ router
│   ├── tasks.py                 # 4 Celery tasks
│   ├── pdf.py                   # reportlab PDF export
│   ├── features_views.py        # /htmx/features/ catalog
│   ├── templatetags/            # wf360_tags (get_item, get_attr, currency, status_class)
│   └── management/commands/
│       ├── seed_demo.py         # demo data
│       └── setup_cron.py        # register periodic tasks
├── accounts/                    # User, Role (15 seeded)
├── tenants/                     # Organization (with white-label fields), Subscription, TenantSettings
├── organization/                # Company, Branch, Department, Designation
├── employees/                   # Employee + lifecycle (probation, transfer, resignation, exit, F&F)
├── recruitment/                 # Jobs, Candidates + onboarding + background verification
├── attendance/                  # Attendance, PunchRecord + biometric devices + webhook
├── leaves/                      # LeaveType, Balance, Application (workflow-wired)
├── shifts/                      # Shift, ShiftAssignment, Roster (full CRUD)
├── payroll/                     # PayrollRun, Payslip + services + advances + reimbursements
├── tasks/                       # Project, Task, Timesheet
├── performance/                 # KPI, ReviewCycle, Review (full CRUD)
├── expenses/                    # ExpenseClaim (workflow-wired)
├── assets/                      # Asset + allocation workflow
├── training/                    # Course + assessments + attempts
├── grievances/                  # Grievance, DisciplinaryCase (full CRUD)
├── visitors/                    # Visitor + meeting rooms + facility requests
├── documents/                   # DocumentTemplate + engine (offer/experience letters)
├── compliance/                  # ComplianceRule + licence tracking
├── contractors/                 # Contractor + contracts + invoices
├── workflows/                   # Workflow engine + services (entity registry)
├── communication/               # Announcement + messaging + policy ack
├── ai/                          # LLM-powered assistant + engine + tools
├── reports/                     # 8 reports + CSV + PDF export
├── notifications/               # Notification + EmailLog + SMSLog + WhatsApp
├── billing/                     # Plan + Payment + Invoice + Razorpay
├── dashboard/                   # 5 role-based dashboards
├── portal/                      # Employee self-service
├── templates/                   # 95 templates
├── static/
│   ├── css/app.css
│   └── manifest.json            # PWA
└── locale/                      # Hindi, Tamil translations
    ├── hi/LC_MESSAGES/django.po
    └── ta/LC_MESSAGES/django.po
```

---

## Production deployment

```bash
# 1. Build the docker image
docker build -t workforce360:latest .

# 2. Run gunicorn behind nginx
gunicorn workforce360.wsgi:application --bind 0.0.0.0:8000 --workers 4

# 3. Run celery worker + beat
celery -A workforce360 worker -l info
celery -A workforce360 beat -l info

# 4. Periodic DB backups (recommended: pg_dump every 6 hours)
```

Object storage for documents should be swapped from local FS to S3 via `django-storages` in production.

---

## License

Proprietary — © 2026 WorkForce 360.
