from pathlib import Path

p = Path("main.py")
source = p.read_text(encoding="utf-8-sig")

if "from core.human_review import" in source:
    raise SystemExit("Human Review API already integrated")

updated = "from core.human_review import submit_review, get_review\n" + source

updated += """

class HumanReviewRequest(BaseModel):
    reviewer: str
    decision: str
    reason: str

@app.post("/api/history/{run_id}/review")
def create_review(run_id: str, request: HumanReviewRequest):
    try:
        return submit_review(
            run_id, request.reviewer,
            request.decision, request.reason
        )
    except ValueError as exc:
        raise HTTPException(409, str(exc))

@app.get("/api/history/{run_id}/review")
def read_review(run_id: str):
    record = get_verification(run_id)
    if record is None:
        raise HTTPException(404, "Verification run not found")
    if not record["integrity_verified"]:
        raise HTTPException(409, "Report integrity verification failed")
    review = get_review(run_id)
    return {
        "run_id": run_id,
        "verification_decision": record["decision"],
        "review_status": "COMPLETED" if review else "PENDING",
        "review": review,
        "payment_executed": False
    }
"""

compile(updated, str(p), "exec")
p.with_suffix(".review.bak").write_text(source, encoding="utf-8")
p.write_text(updated, encoding="utf-8")
print("HUMAN REVIEW API INTEGRATION SUCCESSFUL")
