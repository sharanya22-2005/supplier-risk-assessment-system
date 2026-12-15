
def generate_explanations(risk_level, compliance, scoring_reasons):

    explanations = []

    # 1. Explain mandatory compliance failures
    for violation in compliance["violations"]:

        explanations.append(
            f"Flagged {risk_level}: {violation}"
        )

    # 2. Explain scoring factors
    for reason in scoring_reasons:

        explanations.append(reason)

    # 3. If no risk factors exist
    if not explanations:

        explanations.append(
            f"Flagged {risk_level}: No significant risk factors identified."
        )

    return explanations
