
import json
import re
from decimal import Decimal
from pathlib import Path

from core.document_parser import get_value


def audit_amount(value):
    amount = Decimal(str(value).replace(",", ""))

    if not amount.is_finite():
        raise ValueError("Invalid amount")

    if amount < 0 or amount != amount.to_integral_value():
        raise ValueError("Invalid INR amount")

    return amount


def independent_financial_audit(
    documents,
    payment_history_path,
    payment_result
):
    try:
        contract = documents["contract"]
        invoice = documents["invoice"]
        po = documents["purchase_order"]

        total = audit_amount(
            get_value(contract, "contract_value")
        )

        po_total = audit_amount(
            get_value(po, "total_value")
        )

        claim = audit_amount(
            get_value(invoice, "claim_amount")
        )

        po_number = get_value(po, "po_number")
        invoice_number = get_value(
            invoice, "invoice_number"
        )

        milestone = get_value(invoice, "milestone")

        if not po_number or not invoice_number:
            raise ValueError("Missing identifiers")

        if milestone != "FAT":
            raise ValueError("Unsupported milestone")

        if total != po_total or total <= 0 or claim <= 0:
            raise ValueError("Invalid financial documents")

        for document in (contract, invoice):
            if get_value(document, "po_number") != po_number:
                raise ValueError("PO reference mismatch")

        for document in (po, invoice):
            if get_value(document, "currency") != "INR":
                raise ValueError("Unsupported currency")

        percentage_text = get_value(
            contract, "fat_milestone"
        )

        match = re.search(
            r"(\d+(?:\.\d+)?)\s*(?:percent|%)",
            percentage_text or "",
            re.IGNORECASE
        )

        if not match:
            raise ValueError("Missing FAT percentage")

        percentage = Decimal(match.group(1))

        if not 0 < percentage <= 100:
            raise ValueError("Invalid milestone percentage")

        eligible = total * percentage / Decimal("100")

        history = json.loads(
            Path(payment_history_path).read_text(
                encoding="utf-8-sig"
            )
        )

        if not isinstance(history, list):
            raise ValueError("Invalid payment ledger")

        total_paid = Decimal("0")
        milestone_paid = Decimal("0")
        duplicate = False
        pending = False

        for row in history:
            required = {
                "invoice_number",
                "po_number",
                "milestone",
                "amount",
                "status"
            }

            if not isinstance(row, dict):
                raise ValueError("Invalid ledger record")

            if not required.issubset(row):
                raise ValueError("Incomplete ledger record")

            for field in (
                "invoice_number",
                "po_number",
                "milestone",
                "status"
            ):
                if not isinstance(row[field], str):
                    raise ValueError("Invalid ledger field")

                if not row[field].strip():
                    raise ValueError("Empty ledger field")

            amount = audit_amount(row["amount"])

            if row["status"] not in (
                "PAID", "PENDING", "CANCELLED"
            ):
                raise ValueError("Unknown payment status")

            if row["po_number"] != po_number:
                continue

            if row["status"] == "PENDING":
                pending = True

            if row["status"] != "PAID":
                continue

            total_paid += amount

            if row["milestone"] == milestone:
                milestone_paid += amount

            if (
                row["invoice_number"].strip().casefold()
                == invoice_number.strip().casefold()
            ):
                duplicate = True

        remaining_contract = max(
            Decimal("0"), total - total_paid
        )

        remaining_milestone = max(
            Decimal("0"), eligible - milestone_paid
        )

        maximum_payment = min(
            remaining_contract,
            remaining_milestone
        )

        excess = max(
            Decimal("0"), claim - maximum_payment
        )

        expected = {
            "claim_amount": claim,
            "contract_value": total,
            "previous_payments": total_paid,
            "milestone_paid": milestone_paid,
            "remaining_contract_balance": remaining_contract,
            "remaining_milestone_balance": remaining_milestone,
            "maximum_eligible_payment": maximum_payment,
            "excess_amount": excess
        }

        mismatches = []

        for field, value in expected.items():
            reported = payment_result.data.get(field)

            try:
                reported_value = Decimal(str(reported))
            except Exception:
                reported_value = None

            if reported_value != value:
                mismatches.append({
                    "field": field,
                    "expected": str(value),
                    "reported": str(reported)
                })

        if payment_result.data.get(
            "duplicate_detected"
        ) is not duplicate:
            mismatches.append({
                "field": "duplicate_detected",
                "expected": duplicate,
                "reported": payment_result.data.get(
                    "duplicate_detected"
                )
            })

        expected_status = (
            "FAIL" if duplicate or excess > 0
            else "REVIEW" if pending
            else "PASS"
        )

        if payment_result.status != expected_status:
            mismatches.append({
                "field": "payment_agent_status",
                "expected": expected_status,
                "reported": payment_result.status
            })

        status = (
            "FAIL" if mismatches or duplicate or excess > 0
            else "REVIEW" if pending
            else "PASS"
        )

        return {
            "status": status,
            "calculation_match": not mismatches,
            "mismatches": mismatches,
            "independent_calculations": {
                key: str(value)
                for key, value in expected.items()
            },
            "duplicate_detected": duplicate,
            "pending_payment_detected": pending,
            "ledger_records_checked": len(history)
        }

    except Exception as error:
        return {
            "status": "REVIEW",
            "calculation_match": False,
            "reason": str(error)
        }
