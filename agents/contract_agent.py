
from time import perf_counter
from decimal import Decimal, InvalidOperation
import re

from core.schemas import AgentResult, Finding
from core.document_parser import get_value, get_evidence


def run_contract_agent(documents):

    start = perf_counter()
    findings = []
    data = {}

    contract = documents.get("contract")
    po = documents.get("purchase_order")
    invoice = documents.get("invoice")

    def finish(status):
        return AgentResult(
            agent_name="Contract Intelligence Agent",
            status=status,
            findings=findings,
            data=data,
            execution_time_ms=round(
                (perf_counter() - start) * 1000, 2
            )
        )

    if not contract or not po or not invoice:

        findings.append(
            Finding(
                code="CONTRACT_DOCUMENT_MISSING",
                title="Required document missing",
                description=(
                    "Contract, purchase order and "
                    "invoice are required."
                ),
                severity="CRITICAL",
                status="UNKNOWN"
            )
        )

        return finish("REVIEW")

    contract_value = get_value(
        contract, "contract_value"
    )

    po_value = get_value(
        po, "total_value"
    )

    milestone = get_value(
        invoice, "milestone"
    )

    contract_po = get_value(
        contract, "po_number"
    )

    actual_po = get_value(
        po, "po_number"
    )

    invoice_po = get_value(
        invoice, "po_number"
    )

    if not all([
        contract_value,
        po_value,
        milestone,
        contract_po,
        actual_po,
        invoice_po
    ]):

        findings.append(
            Finding(
                code="CONTRACT_DATA_INCOMPLETE",
                title="Incomplete contractual information",
                description=(
                    "Required contract fields are missing "
                    "or contradictory."
                ),
                severity="CRITICAL",
                status="UNKNOWN"
            )
        )

        return finish("REVIEW")

    if not contract_po == actual_po == invoice_po:

        findings.append(
            Finding(
                code="CONTRACT_PO_MISMATCH",
                title="Purchase order reference mismatch",
                description=(
                    "Contract, invoice and purchase "
                    "order references do not match."
                ),
                severity="CRITICAL",
                status="FAIL",
                evidence=(
                    get_evidence(contract, "po_number")
                    + get_evidence(po, "po_number")
                    + get_evidence(invoice, "po_number")
                )
            )
        )

        return finish("FAIL")

    try:

        total = Decimal(
            contract_value.replace(",", "")
        )

        purchase_total = Decimal(
            po_value.replace(",", "")
        )

        if (
            not total.is_finite()
            or not purchase_total.is_finite()
            or total <= 0
            or purchase_total <= 0
        ):
            raise ValueError("Invalid contract amount")

    except (InvalidOperation, ValueError):

        findings.append(
            Finding(
                code="INVALID_CONTRACT_AMOUNT",
                title="Invalid financial data",
                description="Contract amount is invalid.",
                severity="CRITICAL",
                status="UNKNOWN"
            )
        )

        return finish("REVIEW")

    if total != purchase_total:

        findings.append(
            Finding(
                code="CONTRACT_VALUE_MISMATCH",
                title="Contract and PO value mismatch",
                description=(
                    "Contract value differs from "
                    "purchase order value."
                ),
                severity="CRITICAL",
                status="FAIL",
                evidence=(
                    get_evidence(contract, "contract_value")
                    + get_evidence(po, "total_value")
                )
            )
        )

        return finish("FAIL")

    milestone = milestone.strip().upper()

    milestone_fields = {
        "ADVANCE": "advance_payment",
        "FAT": "fat_milestone",
        "DELIVERY": "delivery_milestone",
        "FINAL_ACCEPTANCE": "final_acceptance"
    }

    field = milestone_fields.get(milestone)

    percentage_text = (
        get_value(contract, field)
        if field else None
    )

    match = re.fullmatch(
        r"(\d+(?:\.\d+)?)\s*(?:percent|%)",
        percentage_text or "",
        flags=re.IGNORECASE
    )

    if not match:

        findings.append(
            Finding(
                code="MILESTONE_NOT_VERIFIED",
                title="Milestone eligibility unknown",
                description=(
                    "Unable to verify the contractual "
                    "milestone percentage."
                ),
                severity="CRITICAL",
                status="UNKNOWN"
            )
        )

        return finish("REVIEW")

    percentage = Decimal(match.group(1))

    if not 0 < percentage <= 100:

        findings.append(
            Finding(
                code="INVALID_MILESTONE_PERCENTAGE",
                title="Invalid milestone percentage",
                description="Percentage is outside valid limits.",
                severity="CRITICAL",
                status="FAIL"
            )
        )

        return finish("FAIL")

    eligible_amount = total * percentage / 100

    requirements = get_value(
        contract,
        f"{milestone.lower()}_requirements"
    )

    if not requirements:

        findings.append(
            Finding(
                code="REQUIREMENTS_MISSING",
                title="Milestone requirements unavailable",
                description=(
                    "Payment eligibility cannot be "
                    "established without requirements."
                ),
                severity="CRITICAL",
                status="UNKNOWN"
            )
        )

        return finish("REVIEW")

    data = {
        "po_number": actual_po,
        "contract_value": str(total),
        "milestone": milestone,
        "milestone_percentage": str(percentage),
        "eligible_amount": str(eligible_amount),
        "requirements": requirements
    }

    findings.append(
        Finding(
            code="CONTRACT_VERIFIED",
            title="Contractual milestone identified",
            description=(
                f"{milestone} milestone allows "
                f"{percentage}% of contract value. "
                f"Eligible amount: INR {eligible_amount}"
            ),
            severity="INFO",
            status="PASS",
            evidence=(
                get_evidence(contract, field)
                + get_evidence(contract, "contract_value")
                + get_evidence(
                    contract,
                    f"{milestone.lower()}_requirements"
                )
            )
        )
    )

    return finish("PASS")
