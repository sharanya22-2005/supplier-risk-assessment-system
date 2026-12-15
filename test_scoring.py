
from risk_engine.data.supplier_data import suppliers
from risk_engine.rules import check_compliance
from risk_engine.scoring import calculate_risk_score


for supplier in suppliers:

    name = supplier["supplier_data"]["name"]

    documents = supplier["documents"]
    assessment = supplier["assessment"]

    compliance = check_compliance(documents)

    result = calculate_risk_score(
        documents,
        assessment,
        compliance
    )

    score = result["risk_score"]

    if compliance["risk_flag"]:
        risk_level = "High Risk"

    elif score <= 29:
        risk_level = "Low Risk"

    elif score <= 59:
        risk_level = "Medium Risk"

    else:
        risk_level = "High Risk"

    print("\nSupplier:", name)
    print("Risk Score:", score)
    print("Risk Level:", risk_level)

    print("Scoring Reasons:")

    for reason in result["scoring_reasons"]:
        print("-", reason)
