
from time import perf_counter
from decimal import Decimal, InvalidOperation
from pathlib import Path
import json

from core.schemas import AgentResult, Finding, Evidence
from core.document_parser import get_value, get_evidence


def parse_amount(value):
    amount = Decimal(str(value).replace(",", ""))

    if not amount.is_finite() or amount < 0:
        raise ValueError("Invalid amount")

    if amount != amount.to_integral_value():
        raise ValueError("Fractional INR not supported")

    return amount


def run_payment_agent(
    documents,
    contract_result,
    payment_history_path
):
    start = perf_counter()
    findings = []
    data = {}

    def add(code, title, description, status,
            evidence=None, exposure=0):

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
                evidence=evidence or [],
                financial_exposure=int(exposure)
            )
        )

    def finish():

        if any(f.status == "FAIL" for f in findings):
            status = "FAIL"
        elif any(f.status == "UNKNOWN" for f in findings):
            status = "REVIEW"
        else:
            status = "PASS"

        return AgentResult(
            agent_name="Payment Reconciliation Agent",
            status=status,
            findings=findings,
            data=data,
            execution_time_ms=round(
                (perf_counter() - start) * 1000, 2
            )
        )

    invoice = documents.get("invoice")
    po = documents.get("purchase_order")

    if not invoice or not po or contract_result.status != "PASS":

        add(
            "PAYMENT_DATA_MISSING",
            "Payment verification unavailable",
            "Verified contract, PO and invoice required.",
            "UNKNOWN"
        )

        return finish()

    invoice_number = get_value(
        invoice, "invoice_number"
    )

    po_number = contract_result.data["po_number"]
    milestone = contract_result.data["milestone"]

    if not invoice_number:

        add(
            "INVOICE_ID_MISSING",
            "Invoice number missing",
            "Cannot verify duplicate payment.",
            "UNKNOWN"
        )

        return finish()

    if (
        get_value(invoice, "currency") != "INR"
        or get_value(po, "currency") != "INR"
    ):

        add(
            "CURRENCY_NOT_VERIFIED",
            "Currency verification failed",
            "Only INR claims are currently supported.",
            "UNKNOWN"
        )

        return finish()

    try:

        claim = parse_amount(
            get_value(invoice, "claim_amount")
        )

        eligible = parse_amount(
            contract_result.data["eligible_amount"]
        )

        total = parse_amount(
            contract_result.data["contract_value"]
        )

        if claim <= 0:
            raise ValueError("Invalid claim")

    except (InvalidOperation, ValueError, KeyError):

        add(
            "INVALID_AMOUNT",
            "Invalid financial amount",
            "Claim or contract amount is invalid.",
            "UNKNOWN"
        )

        return finish()

    data["claim_amount"] = int(claim)

    try:

        path = Path(payment_history_path)

        history = json.loads(
            path.read_text(encoding="utf-8")
        )

        if not isinstance(history, list):
            raise ValueError("Invalid payment history")

        for row in history:

            if not isinstance(row, dict):
                raise ValueError("Invalid record")

            for key in (
                "invoice_number", "po_number",
                "milestone", "status"
            ):

                if not isinstance(row.get(key), str):
                    raise ValueError("Invalid field")

                if not row[key].strip():
                    raise ValueError("Empty field")

            parse_amount(row["amount"])

            if row["status"] not in (
                "PAID", "PENDING", "CANCELLED"
            ):
                raise ValueError("Invalid payment status")

    except (
        OSError, ValueError, InvalidOperation,
        KeyError, TypeError
    ):

        add(
            "HISTORY_UNAVAILABLE",
            "Payment history unavailable",
            "Missing or invalid payment records.",
            "UNKNOWN"
        )

        return finish()

    paid = Decimal("0")
    milestone_paid = Decimal("0")
    duplicates = []
    pending = []
    history_evidence = []

    for index, row in enumerate(history, start=1):

        if row["po_number"] != po_number:
            continue

        source = Evidence(
            document=path.name,
            page=1,
            field=f"record_{index}",
            value=str(row["amount"]),
            excerpt=json.dumps(row)
        )

        if row["status"] == "PENDING":
            pending.append(source)

        if row["status"] != "PAID":
            continue

        amount = parse_amount(row["amount"])

        paid += amount
        history_evidence.append(source)

        if row["milestone"] == milestone:
            milestone_paid += amount

        if (
            row["invoice_number"].strip().upper()
            == invoice_number.strip().upper()
        ):
            duplicates.append(source)

    remaining_contract = max(
        Decimal("0"), total - paid
    )

    remaining_milestone = max(
        Decimal("0"), eligible - milestone_paid
    )

    allowed = min(
        remaining_contract,
        remaining_milestone
    )

    excess = max(
        Decimal("0"), claim - allowed
    )

    invoice_evidence = get_evidence(
        invoice, "claim_amount"
    )

    if duplicates:

        add(
            "DUPLICATE_INVOICE",
            "Previously paid invoice detected",
            f"Invoice {invoice_number} already exists "
            "in paid records.",
            "FAIL",
            get_evidence(invoice, "invoice_number")
            + duplicates,
            claim
        )

    else:

        add(
            "INVOICE_UNIQUE",
            "Invoice number verified",
            "No matching paid invoice found for this PO.",
            "PASS",
            get_evidence(invoice, "invoice_number")
        )

    if pending:

        add(
            "PENDING_PAYMENT_EXISTS",
            "Pending payment requires reconciliation",
            "Existing pending payments must be resolved.",
            "UNKNOWN",
            pending
        )

    if excess > 0:

        add(
            "EXCESS_PAYMENT",
            "Claim exceeds remaining eligibility",
            f"Claim exceeds available balance by INR {excess}.",
            "FAIL",
            invoice_evidence + history_evidence,
            excess
        )

    else:

        add(
            "PAYMENT_WITHIN_LIMIT",
            "Claim within contractual limit",
            f"Claim INR {claim} is within INR {allowed}.",
            "PASS",
            invoice_evidence + history_evidence
        )

    data.update({
        "invoice_number": invoice_number,
        "claim_amount": int(claim),
        "contract_value": int(total),
        "previous_payments": int(paid),
        "milestone_paid": int(milestone_paid),
        "remaining_contract_balance": int(
            remaining_contract
        ),
        "remaining_milestone_balance": int(
            remaining_milestone
        ),
        "maximum_eligible_payment": int(allowed),
        "duplicate_detected": bool(duplicates),
        "excess_amount": int(excess),
        "financial_exposure": int(
            claim if duplicates else excess
        )
    })

    return finish()
