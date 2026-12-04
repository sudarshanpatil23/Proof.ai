from core.orchestrator import verify_case
from core.database import save_verification
from core.human_review import submit_review, get_review

valid = verify_case("data/documents/case_002_valid", use_ai=False)
invalid = verify_case("data/documents/case_001_invalid", use_ai=False)

valid_id = save_verification(valid)
invalid_id = save_verification(invalid)

review = submit_review(valid_id, "Demo Finance Reviewer", "APPROVED", "All verification checks passed")
assert review["decision"] == "APPROVED"
assert review["payment_executed"] is False
assert get_review(valid_id)["decision"] == "APPROVED"
print("VALID PAYMENT REVIEW: PASS")

try:
    submit_review(invalid_id, "Demo Finance Reviewer", "APPROVED", "Approve payment")
except ValueError as e:
    assert "HOLD payment" in str(e)
    print("UNSAFE APPROVAL BLOCKED: PASS")
else:
    raise AssertionError("Unsafe approval was allowed")

try:
    submit_review(valid_id, "Demo Finance Reviewer", "APPROVED", "Second approval")
except ValueError as e:
    assert "already been reviewed" in str(e)
    print("DUPLICATE APPROVAL BLOCKED: PASS")
else:
    raise AssertionError("Duplicate approval was allowed")

print("ALL HUMAN REVIEW TESTS PASSED")
