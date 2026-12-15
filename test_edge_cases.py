
from risk_engine.engine import evaluate_supplier_risk

# Test 1: Perfect supplier
supplier1 = {
    "name": "Perfect Supplier"
}

documents1 = {
    "iso_certificate": True,
    "gst_certificate": True,
    "business_license": True
}

assessment1 = {
    "quality_complaints": 0,
    "delivery_performance": "good",
    "financial_stability": "strong"
}

# Test 2: Missing all mandatory documents
supplier2 = {
    "name": "Non-Compliant Supplier"
}

documents2 = {
    "iso_certificate": False,
    "gst_certificate": False,
    "business_license": False
}

assessment2 = {
    "quality_complaints": 5,
    "delivery_performance": "poor",
    "financial_stability": "weak"
}


test_cases = [
    (supplier1, documents1, assessment1),
    (supplier2, documents2, assessment2)
]

for supplier, documents, assessment in test_cases:

    result = evaluate_supplier_risk(
        supplier,
        documents,
        assessment
    )

    print("\n============================")
    print("SUPPLIER:", result["supplier_name"])
    print("SCORE:", result["risk_score"])
    print("RISK:", result["risk_level"])
    print("COMPLIANCE:", result["compliance_status"])

    print("EXPLANATIONS:")
    for reason in result["explanations"]:
        print("-", reason)
