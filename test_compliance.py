
from risk_engine.data.supplier_data import suppliers
from risk_engine.rules import check_compliance


for supplier in suppliers:

    name = supplier["supplier_data"]["name"]
    documents = supplier["documents"]

    result = check_compliance(documents)

    print("\nSupplier:", name)
    print("Compliance:", result["compliance_status"])
    print("High Risk Flag:", result["risk_flag"])

    if result["violations"]:
        print("Violations:")

        for violation in result["violations"]:
            print("-", violation)
    else:
        print("All mandatory documents submitted.")