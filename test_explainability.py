
from risk_engine.data.supplier_data import suppliers
from risk_engine.rules import check_compliance
from risk_engine.scoring import calculate_risk_score
from risk_engine.explainability import generate_explanations


for supplier in suppliers:

    name = supplier["supplier_data"]["name"]

    documents = supplier["documents"]
    assessment = supplier["assessment"]

    # Check compliance
    compliance = check_compliance(documents)

    # Calculate score
    result = calculate_risk_score(
        documents,
        assessment,
        compliance
    )

    score = result["risk_score"]

    # Determine risk category
    if compliance["risk_flag"]:
        risk_level = "High Risk"

    elif score <= 29:
        risk_level = "Low Risk"

    elif score <= 59:
        risk_level = "Medium Risk"

    else:
        risk_level = "High Risk"

    # Generate explanations
    explanations = generate_explanations(
        risk_level,
        compliance,
        result["scoring_reasons"]
    )

    # Display report
    print("\n================================")
    print("SUPPLIER:", name)
    print("RISK SCORE:", score)
    print("RISK LEVEL:", risk_level)

    print("\nEXPLANATIONS:")

    for explanation in explanations:
        print("-", explanation)
