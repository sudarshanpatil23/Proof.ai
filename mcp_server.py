
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from core.document_parser import parse_document_folder
from core.orchestrator import verify_case

from agents.contract_agent import run_contract_agent
from agents.identity_agent import run_identity_agent
from agents.milestone_agent import run_milestone_agent
from agents.payment_agent import run_payment_agent
from agents.audit_agent import run_audit_agent


mcp = FastMCP("ProofPay AI")

BASE_DIR = (
    Path(__file__).resolve().parent
    / "data"
    / "documents"
).resolve()


def get_case_folder(case_id: str):

    if not case_id or not all(
        c.isalnum() or c in "_-"
        for c in case_id
    ):
        raise ValueError("Invalid case ID")

    folder = (BASE_DIR / case_id).resolve()

    if not folder.is_relative_to(BASE_DIR):
        raise ValueError("Access denied")

    if not folder.is_dir():
        raise ValueError("Case not found")

    return folder


def load_case(case_id: str):

    folder = get_case_folder(case_id)

    documents = parse_document_folder(folder)

    return folder, documents


@mcp.tool()
def verify_contract(case_id: str) -> dict:
    """Verify contractual milestone payment eligibility."""

    _, documents = load_case(case_id)

    result = run_contract_agent(documents)

    return result.model_dump(mode="json")


@mcp.tool()
def verify_identity(case_id: str) -> dict:
    """Check equipment, batch, PO and drawing references."""

    _, documents = load_case(case_id)

    result = run_identity_agent(documents)

    return result.model_dump(mode="json")


@mcp.tool()
def verify_milestone(case_id: str) -> dict:
    """Verify technical evidence for the claimed milestone."""

    _, documents = load_case(case_id)

    contract = run_contract_agent(documents)

    result = run_milestone_agent(
        documents,
        contract
    )

    return result.model_dump(mode="json")


@mcp.tool()
def reconcile_payment(case_id: str) -> dict:
    """Detect duplicate invoices and excess payment claims."""

    folder, documents = load_case(case_id)

    contract = run_contract_agent(documents)

    result = run_payment_agent(
        documents,
        contract,
        folder / "payment_history.json"
    )

    return result.model_dump(mode="json")


@mcp.tool()
def audit_evidence(case_id: str) -> dict:
    """Run independent evidence, financial and security audits."""
    result = verify_case(get_case_folder(case_id), use_ai=False)
    return result.agent_results[-1].model_dump(mode="json")


@mcp.tool()
def verify_full_case(
    case_id: str,
    use_ai: bool = True
) -> dict:
    """Run the complete payment verification workflow.

    Returns HOLD or READY_FOR_HUMAN_REVIEW.
    Never authorizes or executes payment.
    """

    folder = get_case_folder(case_id)

    result = verify_case(
        folder,
        use_ai=use_ai
    )

    return result.model_dump(mode="json")


if __name__ == "__main__":

    mcp.run(transport="stdio")
