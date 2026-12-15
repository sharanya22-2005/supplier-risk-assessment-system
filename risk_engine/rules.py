
# Mandatory Compliance Checking System

MANDATORY_DOCUMENTS = {
    "iso_certificate": "ISO Certification",
    "gst_certificate": "GST Certificate",
    "business_license": "Business License"
}


def check_compliance(documents):

    violations = []

    # Check all mandatory documents
    for document, display_name in MANDATORY_DOCUMENTS.items():

        if not documents.get(document, False):

            violations.append(
                f"Missing mandatory {display_name}"
            )

    # Determine compliance status
    if violations:
        compliance_status = "Failed"
        risk_flag = True
    else:
        compliance_status = "Passed"
        risk_flag = False

    return {
        "compliance_status": compliance_status,
        "risk_flag": risk_flag,
        "violations": violations
    }
