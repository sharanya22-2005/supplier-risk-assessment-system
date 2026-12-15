
from risk_engine.data.supplier_data import suppliers
from risk_engine.engine import evaluate_supplier_risk


for supplier in suppliers:

    result = evaluate_supplier_risk(
        supplier["supplier_data"],
        supplier["documents"],
        supplier["assessment"]
    )

    print("\n================================")
    print("SUPPLIER:", result["supplier_name"])
    print("RISK SCORE:", result["risk_score"])
    print("RISK LEVEL:", result["risk_level"])
    print("COMPLIANCE:", result["compliance_status"])

    print("\nEXPLANATIONS:")

    for explanation in result["explanations"]:
        print("-", explanation)
