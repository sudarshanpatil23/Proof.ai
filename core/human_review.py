import sqlite3
from datetime import datetime, timezone
from contextlib import closing
from core.database import connect, init_db, get_verification

def init_review_db():
    init_db()
    with closing(connect()) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS human_reviews (
                run_id TEXT PRIMARY KEY,
                reviewer TEXT NOT NULL,
                decision TEXT NOT NULL,
                reason TEXT NOT NULL,
                reviewed_at TEXT NOT NULL
            )
        """)
        conn.commit()

def submit_review(run_id, reviewer, decision, reason):
    init_review_db()
    reviewer = reviewer.strip()
    reason = reason.strip()
    decision = decision.strip().upper()

    if not reviewer or not reason:
        raise ValueError("Reviewer and reason are required")

    if decision not in ("APPROVED", "REJECTED"):
        raise ValueError("Invalid review decision")

    record = get_verification(run_id)
    if record is None:
        raise ValueError("Verification run not found")

    if not record["integrity_verified"]:
        raise ValueError("Report integrity check failed")

    if decision == "APPROVED" and (record["decision"] != "READY_FOR_HUMAN_REVIEW" or record["report"]["decision"] != "READY_FOR_HUMAN_REVIEW"):
        raise ValueError("HOLD payment cannot be approved")

    reviewed_at = datetime.now(timezone.utc).isoformat()

    try:
        with closing(connect()) as conn:
            conn.execute("""
                INSERT INTO human_reviews
                VALUES (?, ?, ?, ?, ?)
            """, (run_id, reviewer, decision, reason, reviewed_at))
            conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("This verification run has already been reviewed")

    return {
        "run_id": run_id,
        "reviewer": reviewer,
        "decision": decision,
        "reason": reason,
        "reviewed_at": reviewed_at,
        "payment_executed": False
    }

def get_review(run_id):
    init_review_db()
    with closing(connect()) as conn:
        row = conn.execute(
            "SELECT * FROM human_reviews WHERE run_id = ?",
            (run_id,)
        ).fetchone()
    return dict(row) if row else None
