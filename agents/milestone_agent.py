
from time import perf_counter

from core.schemas import AgentResult, Finding
from core.document_parser import get_value, get_evidence


def run_milestone_agent(documents, contract_result):

    start = perf_counter()
    findings = []

    def finish():

        if any(f.status == "FAIL" for f in findings):
            status = "FAIL"
        elif any(f.status == "UNKNOWN" for f in findings):
            status = "REVIEW"
        else:
            status = "PASS"

        return AgentResult(
            agent_name="Milestone Verification Agent",
            status=status,
            findings=findings,
            data={
                "milestone": contract_result.data.get(
                    "milestone"
                ),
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

    if contract_result.status != "PASS":

        findings.append(
            Finding(
                code="CONTRACT_NOT_VERIFIED",
                title="Contract verification required",
                description=(
                    "Milestone compliance cannot be "
                    "established without verified contract data."
                ),
                severity="CRITICAL",
                status="UNKNOWN"
            )
        )

        return finish()

    milestone = contract_result.data.get("milestone")

    if milestone != "FAT":

        findings.append(
            Finding(
                code="UNSUPPORTED_MILESTONE",
                title="Unsupported milestone",
                description=(
                    "This version supports FAT "
                    "milestone verification only."
                ),
                severity="HIGH",
                status="UNKNOWN"
            )
        )

        return finish()

    requirements = contract_result.data.get(
        "requirements", ""
    )

    supported_requirements = (
        "Passed FAT report, matching equipment ID, "
        "matching batch, approved drawing revision, "
        "material certificate and signed inspection."
    )

    if requirements.strip().casefold() != (
        supported_requirements.casefold()
    ):

        findings.append(
            Finding(
                code="REQUIREMENTS_NEED_REVIEW",
                title="Unrecognized contractual requirements",
                description=(
                    "The current rule set cannot verify "
                    "all contractual requirements."
                ),
                severity="CRITICAL",
                status="UNKNOWN"
            )
        )

        return finish()

    checks = [
        (
            "fat_report",
            "insulation_test",
            "PASS"
        ),
        (
            "fat_report",
            "functional_test",
            "PASS"
        ),
        (
            "fat_report",
            "inspection_result",
            "PASS"
        ),
        (
            "fat_report",
            "inspector_sign_off",
            "SIGNED"
        ),
        (
            "material_certificate",
            "certificate_status",
            "VALID"
        )
    ]

    for document_name, field, expected in checks:

        document = documents.get(document_name)

        actual = (
            get_value(document, field)
            if document else None
        )

        evidence = (
            get_evidence(document, field)
            if document else []
        )

        label = field.replace("_", " ").title()

        if actual is None:

            status = "UNKNOWN"
            severity = "CRITICAL"
            description = (
                f"{label} is missing or contradictory."
            )

        elif actual.strip().upper() != expected:

            status = "FAIL"
            severity = "CRITICAL"
            description = (
                f"Expected {expected}, received {actual}."
            )

        else:

            status = "PASS"
            severity = "INFO"
            description = (
                f"{label} satisfies the configured "
                f"technical check: {actual}."
            )

        findings.append(
            Finding(
                code=f"{field.upper()}_{status}",
                title=label,
                description=description,
                severity=severity,
                status=status,
                evidence=evidence
            )
        )

    return finish()
