from datetime import datetime, timezone
from typing import Dict, Any
from fastapi import HTTPException
from .schemas import (
    SupplierAssessmentCreate,
    RiskEvaluationResult,
    RiskLevel,
    AssessmentResponse,
    ManagerDecisionCreate,
    ManagerDecisionResponse,
)

# In-memory store (replace with Member 1's SQLAlchemy/DB session once merged)
SUPPLIER_WORKFLOW_DB: Dict[str, Dict[str, Any]] = {}


def _run_risk_evaluation(
    supplier_docs: Dict[str, bool], assessment: SupplierAssessmentCreate
) -> RiskEvaluationResult:
    """
    Calls Member 5's risk_engine when available; provides fallback rule evaluation
    so Member 4's workflow can be tested independently.
    """
    try:
        from risk_engine.scorer import evaluate_supplier_risk  # Member 5's module
        return evaluate_supplier_risk(supplier_docs, assessment.model_dump())
    except ImportError:
        score = 0
        reasons = []

        # Hard compliance flags
        if not supplier_docs.get("gst_registered", True):
            score += 45
            reasons.append("Missing valid GST registration.")
        if not supplier_docs.get("business_license", True):
            score += 45
            reasons.append("Missing valid business license.")
        if not supplier_docs.get("mandatory_certifications", True):
            score += 50
            reasons.append("Missing mandatory industry certifications (e.g., IATF 16949 / ISO 9001).")
        if not assessment.meets_minimum_compliance:
            score += 40
            reasons.append("Does not meet company minimum compliance standards.")

        # Performance & financial penalties
        if assessment.quality_complaints_count >= 3:
            score += 30
            reasons.append(f"Repeated quality complaints recorded ({assessment.quality_complaints_count} incidents).")
        elif assessment.quality_complaints_count > 0:
            score += 10
            reasons.append(f"Minor quality complaint history ({assessment.quality_complaints_count} incident(s)).")

        if assessment.on_time_delivery_rate < 85.0 or assessment.delivery_capability_score < 6:
            score += 25
            reasons.append(
                f"Poor delivery performance ({assessment.on_time_delivery_rate}% on-time rate, capability {assessment.delivery_capability_score}/10)."
            )

        if assessment.financial_stability_rating == "Weak":
            score += 25
            reasons.append("Weak financial stability rating increases supply chain disruption risk.")
        elif assessment.financial_stability_rating == "Moderate":
            score += 10
            reasons.append("Moderate financial stability; periodic monitoring advised.")

        # Positive factors
        if not reasons:
            reasons.append("Complete documentation, strong delivery metrics, and zero quality complaints.")

        score = min(score, 100)
        if score >= 50:
            level = RiskLevel.HIGH
        elif score >= 25:
            level = RiskLevel.MEDIUM
        else:
            level = RiskLevel.LOW

        return RiskEvaluationResult(risk_score=score, risk_level=level, reasons=reasons)


def submit_supplier_assessment(
    supplier_id: str,
    payload: SupplierAssessmentCreate,
    supplier_docs: Dict[str, bool] | None = None,
) -> AssessmentResponse:
    record = SUPPLIER_WORKFLOW_DB.setdefault(
        supplier_id,
        {
            "supplier_id": supplier_id,
            "status": "Pending",
            "documents": supplier_docs
            or {
                "gst_registered": True,
                "business_license": True,
                "mandatory_certifications": True,
            },
            "audit_log": [],
        },
    )

    risk_result = _run_risk_evaluation(record["documents"], payload)
    now = datetime.now(timezone.utc)

    record["assessment"] = payload.model_dump()
    record["risk_evaluation"] = risk_result.model_dump()
    record["status"] = "Pending Review"
    record["assessed_at"] = now
    record["audit_log"].append(
        {
            "action": "ASSESSMENT_SUBMITTED",
            "timestamp": now.isoformat(),
            "risk_level": risk_result.risk_level.value,
        }
    )

    return AssessmentResponse(
        supplier_id=supplier_id,
        assessment=payload,
        risk_evaluation=risk_result,
        updated_status=record["status"],
        assessed_at=now,
    )


def apply_manager_decision(
    supplier_id: str, payload: ManagerDecisionCreate
) -> ManagerDecisionResponse:
    if supplier_id not in SUPPLIER_WORKFLOW_DB:
        raise HTTPException(
            status_code=404,
            detail=f"Supplier '{supplier_id}' has no submitted assessment to review.",
        )

    record = SUPPLIER_WORKFLOW_DB[supplier_id]
    if "assessment" not in record:
        raise HTTPException(
            status_code=400,
            detail="Cannot approve or reject a supplier before completing the risk assessment.",
        )

    previous_status = record["status"]
    now = datetime.now(timezone.utc)

    record["status"] = payload.decision.value
    record["decision_details"] = {
        "decision": payload.decision.value,
        "manager_id": payload.manager_id,
        "remarks": payload.remarks,
        "decided_at": now.isoformat(),
    }
    record["audit_log"].append(
        {
            "action": f"DECISION_{payload.decision.name}",
            "manager_id": payload.manager_id,
            "remarks": payload.remarks,
            "timestamp": now.isoformat(),
        }
    )

    return ManagerDecisionResponse(
        supplier_id=supplier_id,
        previous_status=previous_status,
        current_status=payload.decision,
        manager_id=payload.manager_id,
        remarks=payload.remarks,
        decided_at=now,
    )
