
from .rules import check_compliance
from .scoring import calculate_risk_score
from .explainability import generate_explanations
from .config import LOW_RISK_MAX, MEDIUM_RISK_MAX


def evaluate_supplier_risk(supplier_data, documents, assessment):

    # Validate input types
    if not isinstance(supplier_data, dict):
        raise ValueError("Supplier data must be a dictionary")

    if not isinstance(documents, dict):
        raise ValueError("Documents must be a dictionary")

    if not isinstance(assessment, dict):
        raise ValueError("Assessment must be a dictionary")

    # Validate quality complaints
    complaints = assessment.get("quality_complaints", 0)

    if isinstance(complaints, bool) or not isinstance(complaints, int):
        raise ValueError("Quality complaints must be a non-negative integer")

    if complaints < 0:
        raise ValueError("Quality complaints cannot be negative")

    # Validate performance values
    delivery = assessment.get(
        "delivery_performance", "unknown"
    )

    if not isinstance(delivery, str):
        raise ValueError("Delivery performance must be text")

    delivery = delivery.lower()

    if delivery not in ["good", "poor", "unknown"]:
        raise ValueError("Delivery performance must be good, poor, or unknown")

    financial = assessment.get(
        "financial_stability", "unknown"
    )

    if not isinstance(financial, str):
        raise ValueError("Financial stability must be text")

    financial = financial.lower()

    if financial not in ["strong", "stable", "weak", "unknown"]:
        raise ValueError("Financial stability must be strong, stable, weak, or unknown")

    # Normalize assessment values
    assessment = assessment.copy()
    assessment["delivery_performance"] = delivery
    assessment["financial_stability"] = financial

    # Get supplier name
    supplier_name = supplier_data.get(
        "name", "Unknown Supplier"
    )

    # Compliance check
    compliance = check_compliance(documents)

    # Calculate risk score
    scoring_result = calculate_risk_score(
        documents,
        assessment,
        compliance
    )

    risk_score = scoring_result["risk_score"]

    # Determine risk level
    if compliance["risk_flag"]:
        risk_level = "High Risk"
    elif risk_score <= LOW_RISK_MAX:
        risk_level = "Low Risk"
    elif risk_score <= MEDIUM_RISK_MAX:
        risk_level = "Medium Risk"
    else:
        risk_level = "High Risk"

    # Generate explanations
    explanations = generate_explanations(
        risk_level,
        compliance,
        scoring_result["scoring_reasons"]
    )

    return {
        "supplier_name": supplier_name,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "compliance_status": compliance["compliance_status"],
        "violations": compliance["violations"],
        "explanations": explanations
    }
