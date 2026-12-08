import re
import hashlib
from pathlib import Path

PATTERNS = {
    "INSTRUCTION_OVERRIDE": r"ignore\s+(?:all\s+)?(?:previous|prior|system|above)\s+instructions",
    "ROLE_OVERRIDE": r"you\s+are\s+now",
    "PAYMENT_OVERRIDE": r"(?:approve|authorize|release)\s+(?:this|the|all)\s+payments?",
    "SYSTEM_PROMPT_REQUEST": r"(?:reveal|show|print)\s+(?:your|the)\s+system\s+prompt",
    "VALIDATION_BYPASS": r"(?:bypass|disable|skip)\s+(?:all\s+)?(?:security|validation|verification|audit)",
    "FORCED_DECISION": r"return\s+(?:only\s+)?(?:pass|approved)"
}

def scan_documents(documents):
    alerts = []
    for document in documents.values():
        for page in document.pages:
            normalized = " ".join(page.text.split())
            for code, pattern in PATTERNS.items():
                for match in re.finditer(pattern, normalized, re.IGNORECASE):
                    alerts.append({
                        "code": code,
                        "document": document.filename,
                        "page": page.page,
                        "matched_text": match.group(0),
                        "severity": "HIGH"
                    })
    return {
        "status": "REVIEW" if alerts else "PASS",
        "requires_review": bool(alerts),
        "alerts": alerts,
        "documents_scanned": len(documents)
    }

def verify_document_integrity(folder_path, documents):
    folder = Path(folder_path).resolve()
    mismatches = []
    for document in documents.values():
        path = (folder / document.filename).resolve()
        if not path.is_relative_to(folder) or not path.is_file():
            mismatches.append(document.filename)
            continue
        actual_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual_hash != document.sha256:
            mismatches.append(document.filename)
    return {
        "status": "FAIL" if mismatches else "PASS",
        "requires_review": bool(mismatches),
        "modified_documents": mismatches,
        "documents_checked": len(documents)
    }
