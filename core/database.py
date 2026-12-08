import sqlite3
import json
import hashlib
import uuid
from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "proofpay.db"

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with closing(connect()) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS verification_runs (
                run_id TEXT PRIMARY KEY,
                case_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                decision TEXT NOT NULL,
                claim_amount INTEGER NOT NULL,
                amount_on_hold INTEGER NOT NULL,
                report_json TEXT NOT NULL,
                report_hash TEXT NOT NULL
            )
        """)
        conn.commit()

def save_verification(result):
    init_db()
    run_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    payload = json.dumps(result.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()

    with closing(connect()) as conn:
        conn.execute("""
            INSERT INTO verification_runs VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            run_id, result.case_id, created_at,
            result.decision, result.claim_amount,
            result.financial_exposure, payload, digest
        ))
        conn.commit()

    return run_id

def list_verifications(limit=50):
    init_db()
    limit = max(1, min(int(limit), 100))
    with closing(connect()) as conn:
        rows = conn.execute("""
            SELECT run_id, case_id, created_at, decision,
                   claim_amount, amount_on_hold, report_hash
            FROM verification_runs
            ORDER BY created_at DESC LIMIT ?
        """, (limit,)).fetchall()
    return [dict(row) for row in rows]

def get_verification(run_id):
    init_db()
    with closing(connect()) as conn:
        row = conn.execute(
            "SELECT * FROM verification_runs WHERE run_id = ?",
            (run_id,)
        ).fetchone()

    if row is None:
        return None

    record = dict(row)
    payload = record.pop("report_json")
    actual_hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    record["integrity_verified"] = actual_hash == record["report_hash"]
    record["report"] = json.loads(payload) if record["integrity_verified"] else None
    return record
