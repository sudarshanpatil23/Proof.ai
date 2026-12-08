
from time import perf_counter

from core.schemas import AgentResult, Finding
from core.document_parser import get_value


def run_audit_agent(documents, agent_results):

    start = perf_counter()
    findings = []

    expected_agents = {
        "Contract Intelligence Agent",
        "Evidence Identity Agent",
        "Milestone Verification Agent",
        "Payment Reconciliation Agent"
    }

    received_agents = {
        result.agent_name for result in agent_results
    }

    def add(code, title, description, status, evidence=None):

        findings.append(
            Finding(
                code=code,
                title=title,
                description=description,
                severity=(
                    "INFO" if status == "PASS"
                    else "CRITICAL"
                ),
                status=status,
                evidence=evidence or []
            )
        )

    if (
        received_agents != expected_agents
        or len(agent_results) != 4
    ):

        add(
            "AGENT_COVERAGE_INCOMPLETE",
            "Incomplete specialist verification",
            "All four specialist results are required.",
            "UNKNOWN"
        )

    else:

        add(
            "AGENT_COVERAGE_VERIFIED",
            "Specialist coverage verified",
            "All four specialist agents returned results.",
            "PASS"
        )

    source_documents = {
        doc.filename: doc
        for doc in documents.values()
    }

    verified_citations = 0
    invalid_citations = 0
    external_citations = 0

    for result in agent_results:

        if result.status != "PASS":

            add(
                "SPECIALIST_REVIEW_REQUIRED",
                result.agent_name,
                f"Specialist returned {result.status}.",
                "FAIL" if result.status == "FAIL"
                else "UNKNOWN"
            )

        if not result.findings:

            add(
                "FINDINGS_MISSING",
                result.agent_name,
                "Specialist returned no findings.",
                "UNKNOWN"
            )

        for finding in result.findings:

            if finding.status != "PASS":

                add(
                    f"AUDIT_{finding.code}",
                    finding.title,
                    finding.description,
                    finding.status,
                    finding.evidence
                )

            for evidence in finding.evidence:

                if evidence.document == "payment_history.json":

                    external_citations += 1
                    continue

                source = source_documents.get(
                    evidence.document
                )

                if not source:

                    invalid_citations += 1
                    continue

                page = next(
                    (
                        p for p in source.pages
                        if p.page == evidence.page
                    ),
                    None
                )

                excerpt = " ".join(
                    evidence.excerpt.split()
                )

                page_text = (
                    " ".join(page.text.split())
                    if page else ""
                )

                if excerpt and excerpt in page_text:

                    verified_citations += 1

                else:

                    invalid_citations += 1

    if invalid_citations:

        add(
            "INVALID_SOURCE_CITATION",
            "Evidence citation verification failed",
            f"{invalid_citations} citations could not "
            "be matched to source documents.",
            "FAIL"
        )

    elif verified_citations == 0:

        add(
            "NO_VERIFIED_CITATIONS",
            "Source evidence unavailable",
            "No PDF citations could be verified.",
            "UNKNOWN"
        )

    else:

        add(
            "CITATIONS_VERIFIED",
            "PDF source citations verified",
            f"{verified_citations} citation references "
            "matched extracted PDF source text.",
            "PASS"
        )

    payment = next(
        (
            r for r in agent_results
            if r.agent_name == "Payment Reconciliation Agent"
        ),
        None
    )

    claim_amount = 0

    if payment:

        claim_amount = payment.data.get(
            "claim_amount", 0
        )

        try:

            invoice = documents["invoice"]

            actual_claim = int(
                get_value(invoice, "claim_amount")
                .replace(",", "")
            )

            if actual_claim != claim_amount:

                raise ValueError("Claim mismatch")

            if actual_claim <= 0:

                raise ValueError("Invalid claim")

            allowed = payment.data[
                "maximum_eligible_payment"
            ]

            reported_excess = payment.data[
                "excess_amount"
            ]

            expected_excess = max(
                0, actual_claim - allowed
            )

            if expected_excess != reported_excess:

                raise ValueError("Calculation mismatch")

            add(
                "FINANCIAL_CHECK_VERIFIED",
                "Financial consistency verified",
                "Invoice claim and reported excess "
                "calculation are consistent.",
                "PASS"
            )

        except (
            KeyError, ValueError,
            TypeError, AttributeError
        ):

            add(
                "FINANCIAL_CHECK_UNVERIFIED",
                "Financial verification incomplete",
                "Unable to independently check "
                "the reported financial calculation.",
                "UNKNOWN"
            )

    else:

        add(
            "PAYMENT_RESULT_MISSING",
            "Payment result unavailable",
            "Financial verification is incomplete.",
            "UNKNOWN"
        )

    if any(f.status == "FAIL" for f in findings):

        status = "FAIL"

    elif any(f.status == "UNKNOWN" for f in findings):

        status = "REVIEW"

    else:

        status = "PASS"

    decision = (
        "READY_FOR_HUMAN_REVIEW"
        if status == "PASS"
        else "HOLD"
    )

    return AgentResult(
        agent_name="Independent Audit Agent",
        status=status,
        findings=findings,
        data={
            "decision": decision,
            "claim_amount": claim_amount,
            "verified_pdf_citations": verified_citations,
            "invalid_pdf_citations": invalid_citations,
            "external_citations_not_rechecked":
                external_citations,
            "human_approval_required": True
        },
        execution_time_ms=round(
            (perf_counter() - start) * 1000, 2
        )
    )
