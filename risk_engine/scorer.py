from typing import Dict, Any, List
from pydantic import BaseModel

# Configurable risk scoring rules (Administrators can inspect or tune weights)
RISK_CONFIG: Dict[str, Any] = {
    "high_risk_threshold": 50,
    "medium_risk_threshold": 25,
    "weights": {
        "missing_gst": 45,
        "missing_business_license": 45,
        "missing_mandatory_certifications": 50,
        "failed_minimum_compliance": 40,
        "repeated_quality_complaints": 30,
        "minor_quality_complaints": 10,
        "poor_delivery_performance": 25,
        "weak_financial_stability": 25,
        "moderate_financial_stability": 10,
    },
}


class RiskEvaluationOutput(BaseModel):
    risk_score: int
    risk_level: str
    reasons: List[str]
    factor_breakdown: List[Dict[str, Any]]


def evaluate_supplier_risk(
    documents: Dict[str, Any],
    assessment: Dict[str, Any],
) -> RiskEvaluationOutput:
    """
    Explainable AI Supplier Risk-Scoring Engine.
    Evaluates mandatory regulatory documents, quality history, delivery reliability,
    financial stability, and minimum compliance standards.
    """
    w = RISK_CONFIG["weights"]
    score = 0
    reasons: List[str] = []
    breakdown: List[Dict[str, Any]] = []

    # 1. Regulatory & Certification Hard Checks
    if not documents.get("gst_registered", False):
        pts = w["missing_gst"]
        score += pts
        reasons.append("Missing valid GST registration certificate.")
        breakdown.append({"factor": "GST Registration", "impact": f"+{pts}", "status": "Critical Gap"})

    if not documents.get("business_license", False):
        pts = w["missing_business_license"]
        score += pts
        reasons.append("Missing active state/municipal business license.")
        breakdown.append({"factor": "Business License", "impact": f"+{pts}", "status": "Critical Gap"})

    if not documents.get("mandatory_certifications", False):
        pts = w["missing_mandatory_certifications"]
        score += pts
        reasons.append("Missing mandatory automotive certifications (IATF 16949 / ISO 9001) — automatic High-Risk flag.")
        breakdown.append({"factor": "Mandatory Certifications", "impact": f"+{pts}", "status": "High-Risk Flag"})

    if not assessment.get("meets_minimum_compliance", True):
        pts = w["failed_minimum_compliance"]
        score += pts
        reasons.append("Supplier failed minimum company EHS & quality compliance standards.")
        breakdown.append({"factor": "Minimum Compliance", "impact": f"+{pts}", "status": "Critical Gap"})

    # 2. Quality Complaint History & Quality Rating
    complaints = int(assessment.get("quality_complaints_count", 0))
    qual_rating = int(assessment.get("quality_rating", 8))
    if complaints >= 3:
        pts = w["repeated_quality_complaints"]
        score += pts
        reasons.append(f"Repeated quality complaints ({complaints} recorded defects/rejections in past cycles).")
        breakdown.append({"factor": "Quality History", "impact": f"+{pts}", "status": "Warning"})
    elif complaints > 0:
        pts = w["minor_quality_complaints"]
        score += pts
        reasons.append(f"Minor quality complaint history ({complaints} isolated incident(s)).")
        breakdown.append({"factor": "Quality History", "impact": f"+{pts}", "status": "Watch"})
    elif qual_rating >= 8:
        breakdown.append({"factor": "Quality Track Record", "impact": "0 (Positive)", "status": "Strong"})

    # 3. Delivery Schedule & Logistics Reliability
    otd = float(assessment.get("on_time_delivery_rate", 95.0))
    cap = int(assessment.get("delivery_capability_score", 8))
    if otd < 85.0 or cap < 6:
        pts = w["poor_delivery_performance"]
        score += pts
        reasons.append(
            f"Poor delivery schedule performance ({otd:.1f}% on-time delivery; capacity score {cap}/10)."
        )
        breakdown.append({"factor": "Delivery Capability", "impact": f"+{pts}", "status": "Warning"})
    else:
        breakdown.append({"factor": "Delivery Capability", "impact": "0 (Positive)", "status": "Strong"})

    # 4. Financial Stability
    fin = str(assessment.get("financial_stability_rating", "Strong"))
    if fin == "Weak":
        pts = w["weak_financial_stability"]
        score += pts
        reasons.append("Weak financial health increases risk of raw material or production stoppage.")
        breakdown.append({"factor": "Financial Stability", "impact": f"+{pts}", "status": "Warning"})
    elif fin == "Moderate":
        pts = w["moderate_financial_stability"]
        score += pts
        reasons.append("Moderate financial stability; recommend quarterly credit review.")
        breakdown.append({"factor": "Financial Stability", "impact": f"+{pts}", "status": "Watch"})
    else:
        breakdown.append({"factor": "Financial Stability", "impact": "0 (Positive)", "status": "Strong"})

    # Cap score at 100
    score = min(max(score, 0), 100)

    # Mandatory certification missing always forces High Risk
    if not documents.get("mandatory_certifications", False) and score < RISK_CONFIG["high_risk_threshold"]:
        score = RISK_CONFIG["high_risk_threshold"]

    if score >= RISK_CONFIG["high_risk_threshold"]:
        level = "High Risk"
    elif score >= RISK_CONFIG["medium_risk_threshold"]:
        level = "Medium Risk"
    else:
        level = "Low Risk"

    if not reasons:
        reasons.append(
            "Complete regulatory documentation (GST, License, IATF 16949/ISO 9001), strong on-time delivery, and zero quality complaints."
        )

    return RiskEvaluationOutput(
        risk_score=score,
        risk_level=level,
        reasons=reasons,
        factor_breakdown=breakdown,
    )
