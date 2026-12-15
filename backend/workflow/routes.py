from fastapi import APIRouter
from .schemas import (
    SupplierAssessmentCreate,
    AssessmentResponse,
    ManagerDecisionCreate,
    ManagerDecisionResponse,
)
from .service import (
    submit_supplier_assessment,
    apply_manager_decision,
    SUPPLIER_WORKFLOW_DB,
)

router = APIRouter(prefix="/api/suppliers", tags=["Assessment & Approval Workflow"])


@router.post("/{supplier_id}/assessment", response_model=AssessmentResponse)
def create_supplier_assessment(supplier_id: str, payload: SupplierAssessmentCreate):
    """Capture supplier assessment metrics and trigger automated risk classification."""
    return submit_supplier_assessment(supplier_id, payload)


@router.patch("/{supplier_id}/decision", response_model=ManagerDecisionResponse)
def decide_supplier_approval(supplier_id: str, payload: ManagerDecisionCreate):
    """Allow a Procurement Manager to Approve, Reject, or Request Additional Documents."""
    return apply_manager_decision(supplier_id, payload)


@router.get("/{supplier_id}/workflow")
def get_supplier_workflow_status(supplier_id: str):
    """Retrieve current assessment, risk classification, approval status, and audit trail."""
    return SUPPLIER_WORKFLOW_DB.get(
        supplier_id,
        {"supplier_id": supplier_id, "status": "Not Assessed", "audit_log": []},
    )

