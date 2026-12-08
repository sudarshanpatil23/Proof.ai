from core.human_review import submit_review, get_review
from core.database import save_verification, list_verifications, get_verification
from pathlib import Path
import logging
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from core.orchestrator import verify_case
from core.schemas import VerificationResult

ROOT = Path(__file__).resolve().parent
DATA_DIR = (ROOT / "data" / "documents").resolve()
STATIC_DIR = ROOT / "static"
logger = logging.getLogger(__name__)

app = FastAPI(title="ProofPay AI", version="1.0.0", description="Evidence-based supplier payment verification")

class VerificationRequest(BaseModel):
    case_id: str
    use_ai: bool = True

def resolve_case(case_id):
    if not case_id or not all(c.isalnum() or c in "_-" for c in case_id):
        raise HTTPException(400, "Invalid case ID")
    folder = (DATA_DIR / case_id).resolve()
    if not folder.is_relative_to(DATA_DIR):
        raise HTTPException(403, "Access denied")
    if not folder.is_dir():
        raise HTTPException(404, "Case not found")
    return folder

@app.get("/api/health")
def health():
    return {"status": "healthy", "service": "ProofPay AI", "payment_execution_enabled": False}

@app.get("/api/cases")
def list_cases():
    return {"cases": [{"case_id": p.name, "document_count": len(list(p.glob("*.pdf")))} for p in sorted(DATA_DIR.iterdir()) if p.is_dir() and p.resolve().is_relative_to(DATA_DIR)]}

@app.post("/api/verify", response_model=VerificationResult)
def verify(request: VerificationRequest):
    folder = resolve_case(request.case_id)
    try:
        result = verify_case(folder, use_ai=request.use_ai)
        save_verification(result)
        return result
    except Exception:
        logger.exception("Verification failed")
        raise HTTPException(500, "Verification unavailable. Payment must remain on hold.")

@app.get("/")
def dashboard():
    index = STATIC_DIR / "index.html"
    if index.is_file() and index.stat().st_size > 0:
        return FileResponse(index)
    return {"service": "ProofPay AI", "status": "Backend running", "api_documentation": "/docs"}

if STATIC_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/api/history")
def history(limit: int = 50):
    return {"runs": list_verifications(limit)}

@app.get("/api/history/{run_id}")
def history_detail(run_id: str):
    record = get_verification(run_id)
    if record is None:
        raise HTTPException(404, "Verification run not found")
    if not record["integrity_verified"]:
        raise HTTPException(409, "Report integrity verification failed")
    return record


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

# Dynamic document verification
from fastapi import UploadFile, File, Form
from tempfile import TemporaryDirectory
from uuid import uuid4
import json

MAX_UPLOAD_SIZE = 5 * 1024 * 1024

@app.post("/api/verify-upload", response_model=VerificationResult)
def verify_uploaded_documents(
    purchase_order: UploadFile = File(...),
    contract: UploadFile = File(...),
    fat_report: UploadFile = File(...),
    material_certificate: UploadFile = File(...),
    invoice: UploadFile = File(...),
    payment_history: UploadFile = File(...),
    use_ai: bool = Form(False)
):
    documents = {
        "purchase_order.pdf": purchase_order,
        "contract.pdf": contract,
        "fat_report.pdf": fat_report,
        "material_certificate.pdf": material_certificate,
        "invoice.pdf": invoice,
        "payment_history.json": payment_history
    }

    try:
        with TemporaryDirectory() as temp:
            folder = Path(temp) / ("upload_" + uuid4().hex)
            folder.mkdir()

            for filename, uploaded in documents.items():
                content = uploaded.file.read(MAX_UPLOAD_SIZE + 1)

                if not content:
                    raise HTTPException(400, f"Empty file: {filename}")

                if len(content) > MAX_UPLOAD_SIZE:
                    raise HTTPException(413, f"File too large: {filename}")

                if filename.endswith(".pdf"):
                    if not content.startswith(b"%PDF-"):
                        raise HTTPException(400, f"Invalid PDF: {filename}")

                if filename.endswith(".json"):
                    try:
                        ledger = json.loads(content)
                        if not isinstance(ledger, list):
                            raise ValueError("Expected a list")
                    except (ValueError, UnicodeError):
                        raise HTTPException(400, "Invalid payment history JSON")

                (folder / filename).write_bytes(content)

            result = verify_case(folder, use_ai=False)

            return result

    except HTTPException:
        raise
    except Exception:
        logger.exception("Uploaded verification failed")
        raise HTTPException(
            500,
            "Verification failed. Payment must remain on hold."
        )
    finally:
        for uploaded in documents.values():
            uploaded.file.close()

