from pathlib import Path
from core.document_parser import parse_document_folder
from core.financial_audit import independent_financial_audit
from agents.contract_agent import run_contract_agent
from agents.payment_agent import run_payment_agent

folder = Path("data/documents/case_002_valid")
documents = parse_document_folder(folder)
contract = run_contract_agent(documents)
payment = run_payment_agent(documents, contract, folder / "payment_history.json")

baseline = independent_financial_audit(documents, folder / "payment_history.json", payment)
assert baseline["status"] == "PASS", baseline
print("BASELINE FINANCIAL TEST: PASS")
print("Actual eligible payment:", payment.data["maximum_eligible_payment"])

tampered = payment.model_copy(deep=True)
tampered.data["maximum_eligible_payment"] = 4000000
print("Injected eligible payment: 4000000")

result = independent_financial_audit(documents, folder / "payment_history.json", tampered)
print("Independent Audit:", result["status"])
print("Calculation Match:", result["calculation_match"])
print("Detected Mismatches:", result["mismatches"])

assert result["status"] == "FAIL", result
assert result["calculation_match"] is False
assert any(item["field"] == "maximum_eligible_payment" for item in result["mismatches"])

print("FAULT INJECTION TEST: PASS")
