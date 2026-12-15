# Intelligent Supplier Due Diligence & Risk Assessment System

A centralized web application for an automobile manufacturing procurement team (managing 200+ suppliers) to digitize supplier onboarding, verify compliance documentation, automate explainable risk scoring (`Low Risk`, `Medium Risk`, `High Risk`), and streamline manager approval workflows.

---

## Key Features
1. **Role-Based Access Control (RBAC):** Separate logins and permissions for **Administrators** and **Procurement Managers**.
2. **Supplier Registration:** Capture supplier name, contact details, registration number, business category, and location.
3. **Document Verification:** Track submission/verification status of GST registration, business licenses, and mandatory certifications.
4. **Supplier Assessment:** Evaluate delivery capability, quality complaint history, financial stability, and minimum compliance standards.
5. **Explainable AI Risk Engine:** Automatically classify suppliers into **Low**, **Medium**, or **High Risk** with clear human-readable reasons for every score.
6. **Approval Workflow:** Allow managers to **Approve**, **Reject**, or **Request Additional Documents**.
7. **Executive Dashboard:** Real-time metrics for Total, Approved, Pending, and High-Risk suppliers.
8. **Search & Filtering:** Multi-criteria filtering by business category, risk level, and approval status.

---

## Repository Structure

```text
supplier-risk-assessment-system/
├── database/              # Schemas, migrations & 200+ sample supplier seed data
├── backend/
│   ├── auth/              # Authentication, JWT/session handling & RBAC middleware
│   ├── suppliers/         # Supplier registration & document verification APIs
│   └── workflow/          # Supplier assessment & approval workflow APIs
├── risk_engine/           # AI risk-scoring model & explainability generator
├── frontend/
│   ├── src/pages/auth/    # Login & role-based routing
│   ├── src/pages/onboard/ # Supplier registration, document & assessment forms
│   ├── src/pages/dash/    # Executive dashboard & analytics cards
│   └── src/pages/dir/     # Supplier directory, multi-filter & approval modal
├── tests/                 # End-to-end & API integration test suites
├── .gitignore
└── README.md
```

---

## Detailed Team Work Distribution (7 Members)

Each team member owns a dedicated module, folder path, and feature branch to prevent merge conflicts.

### Member 1 (Team Lead) — Database Architecture, Seed Data & Repo Management
* **Assigned Folder:** `database/`
* **Git Branch:** `feature/db-architecture`
* **Detailed Tasks:**
  1. Design relational database schemas (`Users`, `Suppliers`, `Documents`, `Assessments`, `RiskReports`).
  2. Define foreign keys, constraints, and status enums (`Pending`, `Approved`, `Rejected`, `Docs Requested`, `Low Risk`, `Medium Risk`, `High Risk`).
  3. Write database initialization/migration scripts.
  4. Generate a seed script with **200+ realistic automobile industry suppliers** (raw materials, spare parts, electronics) covering edge cases (missing GST, repeated quality complaints, strong performance).
  5. Manage Pull Requests (PRs), resolve merge conflicts, and maintain `main`.
* **Done Criteria:** Database initializes cleanly with 200+ seeded records and all PRs reviewed.

---

### Member 2 — Authentication & Role-Based Access Control (RBAC)
* **Assigned Folders:** `backend/auth/`, `frontend/src/pages/auth/`
* **Git Branch:** `feature/auth-rbac`
* **Detailed Tasks:**
  1. Implement password hashing (bcrypt/argon2) and user registration/login endpoints (`POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`).
  2. Build JWT or secure session token middleware.
  3. Enforce Role-Based Access Control (RBAC) separating **Administrator** (user management, risk threshold configuration) and **Procurement Manager** (supplier onboarding, risk review, approval decisions).
  4. Build the Login UI page and protected frontend route wrappers.
* **Done Criteria:** Unauthorized users are blocked from protected APIs/pages, and Admin vs. Manager permissions are strictly enforced.

---

### Member 3 — Supplier Registration & Document Verification
* **Assigned Folders:** `backend/suppliers/`, `frontend/src/pages/onboard/` (Registration & Docs)
* **Git Branch:** `feature/supplier-onboarding`
* **Detailed Tasks:**
  1. Build CRUD APIs (`POST /api/suppliers`, `GET /api/suppliers/:id`, `PUT /api/suppliers/:id`) capturing supplier name, contact info, registration number, business category, and location.
  2. Build Document Verification endpoints (`POST /api/suppliers/:id/documents`, `PATCH /api/suppliers/:id/documents`) tracking submission and verification flags for **GST Registration**, **Business Licenses**, and **Mandatory Industry Certifications**.
  3. Build the multi-step Supplier Registration & Document Checklist UI form with validation.
* **Done Criteria:** Procurement managers can register a new supplier and record verification statuses for all required compliance documents.

---

### Member 4 — Supplier Assessment & Approval Workflow
* **Assigned Folders:** `backend/workflow/`, `frontend/src/pages/onboard/` (Assessment section)
* **Git Branch:** `feature/approval-workflow`
* **Detailed Tasks:**
  1. Build Assessment APIs (`POST /api/suppliers/:id/assessment`) capturing delivery capability score, historical quality complaint count/rating, financial stability rating, and minimum compliance status.
  2. Trigger the Risk Assessment Engine automatically upon assessment submission.
  3. Build Approval Workflow endpoints (`PATCH /api/suppliers/:id/decision`) enabling managers to **Approve**, **Reject**, or **Request Additional Documents** with mandatory manager remarks and audit timestamps.
* **Done Criteria:** Submitting an assessment updates the supplier's risk report, and manager decisions accurately transition the supplier's approval status.

---

### Member 5 — Intelligent Risk Assessment Engine (AI & Explainability)
* **Assigned Folder:** `risk_engine/`
* **Git Branch:** `feature/ai-risk-engine`
* **Detailed Tasks:**
  1. Build the automated scoring function (`evaluate_supplier_risk(supplier_data, documents, assessment)`) classifying suppliers into **Low Risk**, **Medium Risk**, or **High Risk**.
  2. Implement hard compliance rules (e.g., missing mandatory certification or missing GST/license immediately flags **High Risk**).
  3. Implement weighted penalty/reward logic for repeated quality complaints, poor delivery timelines, financial stability, and complete documentation.
  4. Build the **Explainability Generator** returning a structured list of human-readable reasons (e.g., `"Flagged High Risk: Missing mandatory ISO certification; 4 recorded quality complaints"`).
* **Done Criteria:** Engine deterministically outputs risk tier, numeric risk score, and clear textual explanations for every supplier profile.

---

### Member 6 — Executive Dashboard & Data Visualization
* **Assigned Folder:** `frontend/src/pages/dash/`
* **Git Branch:** `feature/dashboard-ui`
* **Detailed Tasks:**
  1. Build summary KPI cards displaying real-time counts for **Total Suppliers**, **Approved Suppliers**, **Pending Suppliers**, and **High-Risk Suppliers**.
  2. Implement visual charts showing supplier distribution by **Risk Level** (Low/Medium/High) and **Business Category** (Raw Materials, Spare Parts, Electronics).
  3. Add a "Recent High-Risk Alerts" quick-view table linking directly to supplier review panels.
* **Done Criteria:** Dashboard dynamically reflects live database counts and updates immediately after new approvals or registrations.

---

### Member 7 — Directory Search, Filtering & QA Testing
* **Assigned Folders:** `frontend/src/pages/dir/`, `tests/`
* **Git Branch:** `feature/search-filter-qa`
* **Detailed Tasks:**
  1. Build the Supplier Directory page with keyword search (by name/registration ID) and combined multi-criteria filters (**Business Category**, **Risk Level**, **Approval Status**).
  2. Build the Manager Review & Approval Drawer/Modal displaying full supplier details, explainable AI risk reasons, and **Approve / Reject / Request Documents** action buttons.
  3. Write end-to-end integration tests in `tests/` verifying the complete flow: Register $ightarrow$ Verify Docs $ightarrow$ Assess $ightarrow$ AI Risk Score $ightarrow$ Manager Approval.
* **Done Criteria:** All filter combinations work seamlessly, managers can execute decisions from the UI, and all E2E tests pass.

---

## Authentication Integration

From the repository root, install the Python dependencies and seed the demo users/database:

```powershell
py -m pip install -r requirements.txt
py -m database.seed
```

In one terminal, start the backend:

```powershell
py -m uvicorn backend.app:app --reload --host 127.0.0.1 --port 8000
```

In a second terminal:

```powershell
Set-Location frontend
npm.cmd install
npm.cmd run dev
```

Open the frontend URL printed by Vite (normally `http://localhost:5173`). The Vite development proxy forwards `/api` requests to FastAPI on port `8000`. The seeded demonstration accounts are `admin@automfg.com` / `Admin@123` and `rajesh.mgr@automfg.com` / `Manager@123`. Use only for local demos and replace the sample accounts/passwords before deployment.

The login API is available at `POST /api/auth/login`; session restoration uses `GET /api/auth/me`, and logout uses `POST /api/auth/logout`. Authentication uses an HTTP-only, SameSite cookie and in-memory JWT revocation for logout. Set `JWT_SECRET`, `JWT_EXPIRATION_MINUTES`, `COOKIE_SAMESITE`, `ENVIRONMENT`, `CORS_ORIGINS`, and `DATABASE_URL` from `.env.example`.

Protect FastAPI routes with reusable middleware from `backend/auth/security.py`:

```python
from fastapi import Depends
from backend.auth.security import require_role

@router.get("/admin-only")
def admin_only(current_user: dict = Depends(require_role("Administrator"))):
    return {"user_id": current_user["id"]}
```

Use `require_role("Procurement Manager")` for procurement operations. The frontend uses `AuthProvider`, `ProtectedRoute`, and the `/login`, `/admin`, `/manager`, and `/access-denied` routes.

The SQLite-compatible auth repository is used by this workspace because SQLAlchemy compiled extensions are blocked by Windows application policy. Existing SQLAlchemy schema code remains in `database/models.py` and should be used by normal team environments with an supported Python runtime and SQLite/PostgreSQL dependency.

---

## GitHub Collaboration Rules

1. **Never push directly to `main`:** Always work on your assigned `feature/*` branch.
2. **Pull Latest Changes First:** Run `git pull origin main` before starting work each day.
3. **Commit Naming Convention:**
   - `feat:` new feature (e.g., `feat: add GST document verification endpoint`)
   - `fix:` bug fix (e.g., `fix: handle missing certification override in risk engine`)
   - `docs:` documentation updates
4. **Pull Request (PR) Process:**
   - Push your branch: `git push origin feature/your-branch-name`
   - Open a PR into `main` on GitHub and assign **Member 1** for review.
