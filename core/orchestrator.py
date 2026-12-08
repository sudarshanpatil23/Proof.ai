
from pathlib import Path
from time import perf_counter

from core.document_parser import parse_document_folder
from core.schemas import VerificationResult, Finding
from core.semantic_extractor import enrich_documents
from core.financial_audit import independent_financial_audit
from core.security import scan_documents, verify_document_integrity

from agents.contract_agent import run_contract_agent
from agents.identity_agent import run_identity_agent
from agents.milestone_agent import run_milestone_agent
from agents.payment_agent import run_payment_agent
from agents.audit_agent import run_audit_agent


def verify_case(folder_path, use_ai=True):

    start = perf_counter()
    folder = Path(folder_path)

    original_documents = parse_document_folder(folder)
    documents = original_documents
    security_report = scan_documents(original_documents)

    ai_report = {
        "mode": "deterministic_only",
        "requires_review": False
    }

    if use_ai and not security_report["requires_review"]:
        documents, ai_report = enrich_documents(documents)
        ai_report["mode"] = "hybrid_ai"

    contract = run_contract_agent(documents)

    identity = run_identity_agent(documents)

    milestone = run_milestone_agent(
        documents, contract
    )

    payment = run_payment_agent(
        documents,
        contract,
        folder / "payment_history.json"
    )

    results = [
        contract,
        identity,
        milestone,
        payment
    ]

    audit = run_audit_agent(documents, results)

    financial_audit = independent_financial_audit(
        original_documents,
        folder / "payment_history.json",
        payment
    )

    audit.data["independent_financial_audit"] = financial_audit

    financial_status = financial_audit["status"]

    if financial_status == "PASS":

        audit.findings.append(
            Finding(
                code="INDEPENDENT_FINANCIAL_PASS",
                title="Independent financial verification passed",
                description=(
                    "Financial calculations independently "
                    "recomputed from original documents "
                    "and payment history."
                ),
                severity="INFO",
                status="PASS"
            )
        )

    else:

        audit.findings.append(
            Finding(
                code="INDEPENDENT_FINANCIAL_HOLD",
                title="Independent financial verification blocked payment",
                description=(
                    "Independent financial checks detected "
                    "a discrepancy, payment risk or "
                    "unverifiable financial information."
                ),
                severity="CRITICAL",
                status=(
                    "FAIL"
                    if financial_status == "FAIL"
                    else "UNKNOWN"
                )
            )
        )

        if financial_status == "FAIL":
            audit.status = "FAIL"

        elif audit.status != "FAIL":
            audit.status = "REVIEW"

    if ai_report["requires_review"]:

        audit.findings.append(
            Finding(
                code="AI_EXTRACTION_REVIEW",
                title="AI extraction requires review",
                description=(
                    "Missing, conflicting, unsupported "
                    "or unavailable AI extraction results."
                ),
                severity="HIGH",
                status="UNKNOWN"
            )
        )

        if audit.status != "FAIL":
            audit.status = "REVIEW"

    integrity_report = verify_document_integrity(folder, original_documents)
    audit.data["security_scan"] = security_report
    audit.data["document_integrity"] = integrity_report
    audit.data["ai_blocked_by_security"] = bool(use_ai and security_report["requires_review"])

    if security_report["requires_review"] or integrity_report["requires_review"]:
        audit.findings.append(Finding(code="SECURITY_HOLD", title="Security verification blocked payment", description="Suspicious instructions or document modifications detected.", severity="CRITICAL", status="FAIL"))
        audit.status = "FAIL"

    results.append(audit)

    decision = (
        "READY_FOR_HUMAN_REVIEW"
        if all(r.status == "PASS" for r in results)
        else "HOLD"
    )

    claim_amount = payment.data.get("claim_amount", 0)

    financial_exposure = (
        claim_amount if decision == "HOLD" else 0
    )

    audit.data.update({
        "decision": decision,
        "ai_extraction": ai_report,
        "workflow_latency_ms": round(
            (perf_counter() - start) * 1000, 2
        ),
        "human_approval_required": True
    })

    return VerificationResult(
        case_id=folder.name,
        decision=decision,
        claim_amount=claim_amount,
        financial_exposure=financial_exposure,
        agent_results=results,
        human_approval_required=True
    )
