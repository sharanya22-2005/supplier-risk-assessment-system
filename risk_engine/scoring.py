
from .config import *


def calculate_risk_score(documents, assessment, compliance):

    score = 0
    reasons = []

    # 1. Quality complaints
    complaints = assessment.get("quality_complaints", 0)

    if complaints > 0:
        penalty = min(
            complaints * QUALITY_COMPLAINT_PENALTY,
            MAX_QUALITY_PENALTY
        )

        score += penalty

        reasons.append(
            f"{complaints} quality complaints recorded (+{penalty})"
        )

    # 2. Delivery performance
    delivery = assessment.get(
        "delivery_performance", "unknown"
    ).lower()

    if delivery == "poor":
        score += POOR_DELIVERY_PENALTY
        reasons.append("Poor delivery performance (+15)")

    elif delivery == "good":
        score -= GOOD_DELIVERY_REWARD
        reasons.append("Good delivery performance (-10)")

    # 3. Financial stability
    financial = assessment.get(
        "financial_stability", "unknown"
    ).lower()

    if financial == "weak":
        score += WEAK_FINANCIAL_PENALTY
        reasons.append("Weak financial stability (+20)")

    elif financial == "strong":
        score -= STRONG_FINANCIAL_REWARD
        reasons.append("Strong financial stability (-10)")

    # 4. Documentation
    if compliance["compliance_status"] == "Passed":
        score -= COMPLETE_DOCUMENTATION_REWARD
        reasons.append("Complete mandatory documentation (-5)")

    else:
        score += INCOMPLETE_DOCUMENTATION_PENALTY
        reasons.append("Incomplete documentation (+10)")

    # Keep score between 0 and 100
    score = max(0, min(score, 100))

    return {
        "risk_score": score,
        "scoring_reasons": reasons
    }
