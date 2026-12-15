from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from database.connection import get_db
from database.models import (
    Supplier,
    BusinessCategory,
    ApprovalStatus,
    SupplierDocument,
    RiskLevel,
)
from backend.auth.routes import get_current_user
from risk_engine.scorer import evaluate_supplier_risk

router = APIRouter(prefix="/api/suppliers", tags=["Supplier Registration & Documents"])


class SupplierCreate(BaseModel):
    name: str = Field(..., min_length=2)
    contact_person: str = Field(..., min_length=2)
    contact_email: str
    contact_phone: str
    registration_number: str = Field(..., min_length=3)
    category: BusinessCategory
    location: str = Field(..., min_length=2)


class DocumentVerificationUpdate(BaseModel):
    gst_registered: bool
    gst_number: Optional[str] = None
    business_license: bool
    mandatory_certifications: bool
    certification_details: Optional[str] = None


def _serialize_supplier(s: Supplier) -> dict:
    docs = s.documents
    assess = s.assessment
    report = s.risk_report

    # Compute live factor breakdown if assessment & docs exist
    breakdown = []
    if docs and assess:
        eval_out = evaluate_supplier_risk(
            {
                "gst_registered": docs.gst_registered,
                "business_license": docs.business_license,
                "mandatory_certifications": docs.mandatory_certifications,
            },
            {
                "meets_minimum_compliance": assess.meets_minimum_compliance,
                "quality_complaints_count": assess.quality_complaints_count,
                "on_time_delivery_rate": assess.on_time_delivery_rate,
                "delivery_capability_score": assess.delivery_capability_score,
                "financial_stability_rating": assess.financial_stability_rating.value,
            },
        )
        breakdown = eval_out.factor_breakdown

    return {
        "id": s.id,
        "supplier_code": s.supplier_code,
        "name": s.name,
        "contact_person": s.contact_person,
        "contact_email": s.contact_email,
        "contact_phone": s.contact_phone,
        "registration_number": s.registration_number,
        "category": s.category.value,
        "location": s.location,
        "approval_status": s.approval_status.value,
        "created_at": s.created_at.isoformat() if s.created_at else None,
        "documents": {
            "gst_registered": docs.gst_registered if docs else False,
            "gst_number": docs.gst_number if docs else "",
            "business_license": docs.business_license if docs else False,
            "mandatory_certifications": docs.mandatory_certifications if docs else False,
            "certification_details": docs.certification_details if docs else "",
            "verified_by": docs.verified_by if docs else None,
        },
        "assessment": {
            "delivery_capability_score": assess.delivery_capability_score,
            "on_time_delivery_rate": assess.on_time_delivery_rate,
            "quality_complaints_count": assess.quality_complaints_count,
            "quality_rating": assess.quality_rating,
            "financial_stability_rating": assess.financial_stability_rating.value,
            "meets_minimum_compliance": assess.meets_minimum_compliance,
            "assessor_notes": assess.assessor_notes,
        }
        if assess
        else None,
        "risk_report": {
            "risk_score": report.risk_score,
            "risk_level": report.risk_level.value,
            "reasons": report.reasons,
            "factor_breakdown": breakdown,
        }
        if report
        else {
            "risk_score": None,
            "risk_level": "Not Assessed",
            "reasons": ["Awaiting supplier capability & compliance assessment."],
            "factor_breakdown": [],
        },
        "approval_logs": [
            {
                "manager_id": log.manager_id,
                "previous_status": log.previous_status,
                "new_status": log.new_status,
                "remarks": log.remarks,
                "decided_at": log.decided_at.isoformat() if log.decided_at else None,
            }
            for log in sorted(s.approval_logs, key=lambda x: x.id, reverse=True)
        ],
    }


@router.get("/stats")
def get_dashboard_stats(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    suppliers = db.query(Supplier).all()
    total = len(suppliers)
    approved = sum(1 for s in suppliers if s.approval_status == ApprovalStatus.APPROVED)
    pending = sum(
        1
        for s in suppliers
        if s.approval_status in (ApprovalStatus.PENDING, ApprovalStatus.PENDING_REVIEW, ApprovalStatus.DOCS_REQUESTED)
    )
    rejected = sum(1 for s in suppliers if s.approval_status == ApprovalStatus.REJECTED)
    high_risk = sum(1 for s in suppliers if s.risk_report and s.risk_report.risk_level == RiskLevel.HIGH)
    medium_risk = sum(1 for s in suppliers if s.risk_report and s.risk_report.risk_level == RiskLevel.MEDIUM)
    low_risk = sum(1 for s in suppliers if s.risk_report and s.risk_report.risk_level == RiskLevel.LOW)

    by_category = {}
    for cat in BusinessCategory:
        cat_sups = [s for s in suppliers if s.category == cat]
        by_category[cat.value] = {
            "total": len(cat_sups),
            "high_risk": sum(1 for s in cat_sups if s.risk_report and s.risk_report.risk_level == RiskLevel.HIGH),
            "approved": sum(1 for s in cat_sups if s.approval_status == ApprovalStatus.APPROVED),
        }

    high_risk_alerts = [
        _serialize_supplier(s)
        for s in sorted(suppliers, key=lambda x: x.id, reverse=True)
        if s.risk_report and s.risk_report.risk_level == RiskLevel.HIGH and s.approval_status != ApprovalStatus.REJECTED
    ][:6]

    return {
        "total_suppliers": total,
        "approved_suppliers": approved,
        "pending_suppliers": pending,
        "rejected_suppliers": rejected,
        "high_risk_suppliers": high_risk,
        "medium_risk_suppliers": medium_risk,
        "low_risk_suppliers": low_risk,
        "by_category": by_category,
        "high_risk_alerts": high_risk_alerts,
    }


@router.get("")
def list_suppliers(
    search: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    risk_level: Optional[str] = Query(default=None),
    approval_status: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    suppliers = db.query(Supplier).order_by(Supplier.id.desc()).all()
    results = []

    for s in suppliers:
        if search:
            q = search.strip().lower()
            if (
                q not in s.name.lower()
                and q not in s.supplier_code.lower()
                and q not in s.registration_number.lower()
                and q not in s.location.lower()
            ):
                continue

        if category and category != "All" and s.category.value != category:
            continue

        current_risk = s.risk_report.risk_level.value if s.risk_report else "Not Assessed"
        if risk_level and risk_level != "All" and current_risk != risk_level:
            continue

        if approval_status and approval_status != "All" and s.approval_status.value != approval_status:
            continue

        results.append(_serialize_supplier(s))

    return {"count": len(results), "items": results}


@router.post("")
def register_supplier(
    payload: SupplierCreate,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    existing = db.query(Supplier).filter(Supplier.registration_number == payload.registration_number.strip()).first()
    if existing:
        raise HTTPException(status_code=400, detail="A supplier with this registration number already exists.")

    next_num = (db.query(Supplier).count()) + 1
    sup_code = f"SUP-{next_num:03d}"

    supplier = Supplier(
        supplier_code=sup_code,
        name=payload.name.strip(),
        contact_person=payload.contact_person.strip(),
        contact_email=payload.contact_email.strip(),
        contact_phone=payload.contact_phone.strip(),
        registration_number=payload.registration_number.strip(),
        category=payload.category,
        location=payload.location.strip(),
        approval_status=ApprovalStatus.PENDING,
    )
    db.add(supplier)
    db.flush()

    db.add(SupplierDocument(supplier_id=supplier.id))
    db.commit()
    db.refresh(supplier)
    return _serialize_supplier(supplier)


@router.get("/{supplier_code}")
def get_supplier_detail(
    supplier_code: str,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    supplier = db.query(Supplier).filter(Supplier.supplier_code == supplier_code).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found.")
    return _serialize_supplier(supplier)


@router.put("/{supplier_code}/documents")
def update_supplier_documents(
    supplier_code: str,
    payload: DocumentVerificationUpdate,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    supplier = db.query(Supplier).filter(Supplier.supplier_code == supplier_code).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found.")

    doc = supplier.documents
    if not doc:
        doc = SupplierDocument(supplier_id=supplier.id)
        db.add(doc)

    doc.gst_registered = payload.gst_registered
    doc.gst_number = payload.gst_number.strip() if payload.gst_number else None
    doc.business_license = payload.business_license
    doc.mandatory_certifications = payload.mandatory_certifications
    doc.certification_details = payload.certification_details
    doc.verified_by = user["user_code"]
    doc.verified_at = datetime.now(timezone.utc)

    # Re-evaluate risk if an assessment already exists
    if supplier.assessment and supplier.risk_report:
        risk_out = evaluate_supplier_risk(
            {
                "gst_registered": doc.gst_registered,
                "business_license": doc.business_license,
                "mandatory_certifications": doc.mandatory_certifications,
            },
            {
                "meets_minimum_compliance": supplier.assessment.meets_minimum_compliance,
                "quality_complaints_count": supplier.assessment.quality_complaints_count,
                "on_time_delivery_rate": supplier.assessment.on_time_delivery_rate,
                "delivery_capability_score": supplier.assessment.delivery_capability_score,
                "financial_stability_rating": supplier.assessment.financial_stability_rating.value,
            },
        )
        supplier.risk_report.risk_score = risk_out.risk_score
        supplier.risk_report.risk_level = RiskLevel(risk_out.risk_level)
        supplier.risk_report.reasons = risk_out.reasons

    db.commit()
    db.refresh(supplier)
    return _serialize_supplier(supplier)
