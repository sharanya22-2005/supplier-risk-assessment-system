
from risk_engine.engine import evaluate_supplier_risk

supplier = {
    "name": "Validation Test Supplier"
}

documents = {
    "iso_certificate": True,
    "gst_certificate": True,
    "business_license": True
}

test_cases = [
    {
        "quality_complaints": -2,
        "delivery_performance": "good",
        "financial_stability": "strong"
    },
    {
        "quality_complaints": 2,
        "delivery_performance": "average",
        "financial_stability": "strong"
    },
    {
        "quality_complaints": 2,
        "delivery_performance": "good",
        "financial_stability": "unknown_value"
    }
]

for i, assessment in enumerate(test_cases, start=1):

    print("\nTEST CASE:", i)

    try:
        result = evaluate_supplier_risk(
            supplier,
            documents,
            assessment
        )

        print("Risk:", result["risk_level"])

    except ValueError as error:
        print("VALIDATION ERROR:", error)

print("\nTEST CASE: 4 - Missing Documents")

incomplete_documents = {
    "iso_certificate": True
}

valid_assessment = {
    "quality_complaints": 0,
    "delivery_performance": "good",
    "financial_stability": "strong"
}

try:
    result = evaluate_supplier_risk(
        supplier,
        incomplete_documents,
        valid_assessment
    )

    print("RISK SCORE:", result["risk_score"])
    print("RISK LEVEL:", result["risk_level"])
    print("COMPLIANCE:", result["compliance_status"])

    print("EXPLANATIONS:")
    for reason in result["explanations"]:
        print("-", reason)

except ValueError as error:
    print("VALIDATION ERROR:", error)

print("\nTEST CASE: 4 - Missing Documents")

incomplete_documents = {
    "iso_certificate": True
}

valid_assessment = {
    "quality_complaints": 0,
    "delivery_performance": "good",
    "financial_stability": "strong"
}

try:
    result = evaluate_supplier_risk(
        supplier,
        incomplete_documents,
        valid_assessment
    )

    print("RISK SCORE:", result["risk_score"])
    print("RISK LEVEL:", result["risk_level"])
    print("COMPLIANCE:", result["compliance_status"])

    print("EXPLANATIONS:")
    for reason in result["explanations"]:
        print("-", reason)

except ValueError as error:
    print("VALIDATION ERROR:", error)
