# Intelligent Supplier Due Diligence & Risk Assessment System

A full-stack, centralized web application built for an automobile manufacturing procurement team (managing 200+ suppliers) to digitize vendor onboarding, verify compliance documentation, automate explainable AI risk scoring, and streamline manager approval workflows.

## Quick Start (1-Minute Setup)

1. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
2. **Run the Application (Auto-seeds 210 realistic automobile suppliers on first launch):**
   ```bash
   uvicorn backend.main:app --reload
   ```
3. **Open in Browser:**
   Visit **http://127.0.0.1:8000**

## Demo Login Credentials (One-Click Fill Available on Login Screen)
* **Procurement Manager:** `rajesh.mgr@automfg.com` / `Manager@123` (Full access: register suppliers, verify documents, run risk assessments, approve/reject vendors)
* **System Administrator:** `admin@automfg.com` / `Admin@123` (Full access + Admin Risk Thresholds & User Management panel)

## Architecture & Module Map
* `database/` — SQLAlchemy relational schemas (`Users`, `Suppliers`, `Documents`, `Assessments`, `RiskReports`, `ApprovalLogs`) & 210-supplier automobile industry seed generator.
* `backend/auth/` — Session/Token authentication & Role-Based Access Control (Admin vs. Procurement Manager).
* `backend/suppliers/` — Supplier registration CRUD & compliance document verification APIs (GST, Business License, IATF 16949 / ISO 9001).
* `backend/workflow/` — Performance assessment & manager approval decision workflow (`Approved`, `Rejected`, `Docs Requested`).
* `risk_engine/` — Explainable AI risk-scoring engine (`Low Risk`, `Medium Risk`, `High Risk`) with configurable weights and plain-English reason generation.
* `frontend/static/` — Responsive, user-friendly single-page web application (Dashboard, Supplier Directory, Onboarding Wizard, Risk Assessment & Approval Modal, Admin Console).
* `tests/` — Automated `pytest` end-to-end integration tests.
