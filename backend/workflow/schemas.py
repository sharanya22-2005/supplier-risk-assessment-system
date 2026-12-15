from enum import Enum
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field


class ApprovalDecision(str, Enum):
    APPROVED = "Approved"
    REJECTED = "Rejected"
    DOCS_REQUESTED = "Docs Requested"


class RiskLevel(str, Enum):
    LOW = "Low Risk"
    MEDIUM = "Medium Risk"
    HIGH = "High Risk"


class SupplierAssessmentCreate(BaseModel):
    delivery_capability_score: int = Field(..., ge=1, le=10, description="1 (Poor) to 10 (Excellent)")
    on_time_delivery_rate: float = Field(..., ge=0.0, le=100.0, description="Percentage 0-100%")
    quality_complaints_count: int = Field(..., ge=0, description="Number of historical quality complaints")
    quality_rating: int = Field(..., ge=1, le=10, description="1 (Poor) to 10 (Excellent)")
    financial_stability_rating: str = Field(..., pattern="^(Strong|Moderate|Weak)$")
    meets_minimum_compliance: bool
    assessor_notes: Optional[str] = None


class RiskEvaluationResult(BaseModel):
    risk_score: int
    risk_level: RiskLevel
    reasons: List[str]


class AssessmentResponse(BaseModel):
    supplier_id: str
    assessment: SupplierAssessmentCreate
    risk_evaluation: RiskEvaluationResult
    updated_status: str
    assessed_at: datetime


class ManagerDecisionCreate(BaseModel):
    decision: ApprovalDecision
    manager_id: str
    remarks: str = Field(..., min_length=5, description="Mandatory audit remarks for decision")


class ManagerDecisionResponse(BaseModel):
    supplier_id: str
    previous_status: str
    current_status: ApprovalDecision
    manager_id: str
    remarks: str
    decided_at: datetime
