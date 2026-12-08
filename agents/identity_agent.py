
from time import perf_counter

from core.schemas import AgentResult, Finding
from core.document_parser import get_value, get_evidence


def run_identity_agent(documents):

    start = perf_counter()
    findings = []

    po = documents.get("purchase_order")

    def finish():

        if any(f.status == "FAIL" for f in findings):
            status = "FAIL"

        elif any(f.status == "UNKNOWN" for f in findings):
            status = "REVIEW"

        else:
            status = "PASS"

        return AgentResult(
            agent_name="Evidence Identity Agent",
            status=status,
            findings=findings,
            data={
                "total_checks": len(findings),
                "passed_checks": sum(
                    f.status == "PASS" for f in findings
                ),
                "failed_checks": sum(
                    f.status == "FAIL" for f in findings
                ),
                "unknown_checks": sum(
                    f.status == "UNKNOWN" for f in findings
                )
            },
            execution_time_ms=round(
                (perf_counter() - start) * 1000, 2
            )
        )

    if not po:

        findings.append(
            Finding(
                code="PO_MISSING",
                title="Purchase order missing",
                description=(
                    "Equipment identity cannot be verified "
                    "without the purchase order."
                ),
                severity="CRITICAL",
                status="UNKNOWN"
            )
        )

        return finish()

    checks = {
        "fat_report": [
            "po_number",
            "equipment_id",
            "batch_number",
            "drawing_revision"
        ],
        "material_certificate": [
            "po_number",
            "equipment_id",
            "batch_number"
        ],
        "invoice": [
            "po_number"
        ]
    }

    for document_name, required_fields in checks.items():

        document = documents.get(document_name)

        if not document:

            findings.append(
                Finding(
                    code=f"{document_name.upper()}_MISSING",
                    title="Required evidence missing",
                    description=(
                        f"{document_name} is not available."
                    ),
                    severity="CRITICAL",
                    status="UNKNOWN"
                )
            )

            continue

        for field in required_fields:

            expected = get_value(po, field)
            actual = get_value(document, field)

            evidence = (
                get_evidence(po, field)
                + get_evidence(document, field)
            )

            label = field.replace("_", " ").title()

            code = (
                f"{document_name.upper()}_"
                f"{field.upper()}"
            )

            if expected is None or actual is None:

                findings.append(
                    Finding(
                        code=f"{code}_UNKNOWN",
                        title=f"{label} cannot be verified",
                        description=(
                            f"Missing or contradictory {label} "
                            f"in {document_name} or purchase order."
                        ),
                        severity="CRITICAL",
                        status="UNKNOWN",
                        evidence=evidence
                    )
                )

                continue

            if expected.strip().upper() != actual.strip().upper():

                findings.append(
                    Finding(
                        code=f"{code}_MISMATCH",
                        title=f"{label} mismatch",
                        description=(
                            f"Purchase order expects {expected}, "
                            f"but {document_name} contains {actual}."
                        ),
                        severity="CRITICAL",
                        status="FAIL",
                        evidence=evidence
                    )
                )

            else:

                findings.append(
                    Finding(
                        code=f"{code}_MATCH",
                        title=f"{label} verified",
                        description=(
                            f"{document_name} matches the "
                            f"purchase order: {actual}."
                        ),
                        severity="INFO",
                        status="PASS",
                        evidence=evidence
                    )
                )

    return finish()
