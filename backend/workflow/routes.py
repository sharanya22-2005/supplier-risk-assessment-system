from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from database.connection import get_db
from database.models import (
    Supplier,
    ApprovalStatus,
    SupplierAssessment,
    FinancialStability,
    RiskReport,
    RiskLevel,
    ApprovalLog,
)
from backend.auth.routes import get_current_user
from backend.suppliers.routes import _serialize_supplier
from risk_engine.scorer import evaluate_supplier_risk

router = APIRouter(prefix="/api/suppliers", tags=["Assessment & Approval Workflow"])


class AssessmentPayload(BaseModel):
    delivery_capability_score: int = Field(..., ge=1, le=10)
    on_time_delivery_rate: float = Field(..., ge=0.0, le=100.0)
    quality_complaints_count: int = Field(..., ge=0)
    quality_rating: int = Field(..., ge=1, le=10)
    financial_stability_rating: FinancialStability
    meets_minimum_compliance: bool
    assessor_notes: Optional[str] = None


class DecisionPayload(BaseModel):
    decision: ApprovalStatus
    remarks: str = Field(..., min_length=3)


@router.post("/{supplier_code}/assessment")
def submit_assessment(
    supplier_code: str,
    payload: AssessmentPayload,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    supplier = db.query(Supplier).filter(Supplier.supplier_code == supplier_code).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found.")

    assess = supplier.assessment
    if not assess:
        assess = SupplierAssessment(supplier_id=supplier.id)
        db.add(assess)

    assess.delivery_capability_score = payload.delivery_capability_score
    assess.on_time_delivery_rate = payload.on_time_delivery_rate
    assess.quality_complaints_count = payload.quality_complaints_count
    assess.quality_rating = payload.quality_rating
    assess.financial_stability_rating = payload.financial_stability_rating
    assess.meets_minimum_compliance = payload.meets_minimum_compliance
    assess.assessor_notes = payload.assessor_notes
    assess.assessed_at = datetime.now(timezone.utc)

    docs = supplier.documents
    doc_dict = {
        "gst_registered": docs.gst_registered if docs else False,
        "business_license": docs.business_license if docs else False,
        "mandatory_certifications": docs.mandatory_certifications if docs else False,
    }

    risk_out = evaluate_supplier_risk(
        doc_dict,
        {
            "meets_minimum_compliance": payload.meets_minimum_compliance,
            "quality_complaints_count": payload.quality_complaints_count,
            "on_time_delivery_rate": payload.on_time_delivery_rate,
            "delivery_capability_score": payload.delivery_capability_score,
            "financial_stability_rating": payload.financial_stability_rating.value,
        },
    )

    report = supplier.risk_report
    if not report:
        report = RiskReport(supplier_id=supplier.id)
        db.add(report)

    report.risk_score = risk_out.risk_score
    report.risk_level = RiskLevel(risk_out.risk_level)
    report.reasons = risk_out.reasons
    report.evaluated_at = datetime.now(timezone.utc)

    supplier.approval_status = ApprovalStatus.PENDING_REVIEW
    db.commit()
    db.refresh(supplier)
    return _serialize_supplier(supplier)


@router.patch("/{supplier_code}/decision")
def record_approval_decision(
    supplier_code: str,
    payload: DecisionPayload,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    supplier = db.query(Supplier).filter(Supplier.supplier_code == supplier_code).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found.")
    if not supplier.assessment:
        raise HTTPException(status_code=400, detail="Complete the risk assessment before making an approval decision.")

    prev_status = supplier.approval_status.value
    supplier.approval_status = payload.decision

    db.add(
        ApprovalLog(
            supplier_id=supplier.id,
            manager_id=f"{user['full_name']} ({user['user_code']})",
            previous_status=prev_status,
            new_status=payload.decision.value,
            remarks=payload.remarks.strip(),
        )
    )
    db.commit()
    db.refresh(supplier)
    return _serialize_supplier(supplier)
