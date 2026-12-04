from pathlib import Path

p = Path("core/orchestrator.py")
source = p.read_text(encoding="utf-8-sig")

if "from core.security import" in source:
    raise SystemExit("Security already integrated")

changes = [
    ("from core.financial_audit import independent_financial_audit",
     "from core.financial_audit import independent_financial_audit\nfrom core.security import scan_documents, verify_document_integrity"),

    ("    documents = original_documents",
     "    documents = original_documents\n    security_report = scan_documents(original_documents)"),

    ("    if use_ai:",
     "    if use_ai and not security_report[\"requires_review\"]:"),

    ("    results.append(audit)",
     "    integrity_report = verify_document_integrity(folder, original_documents)\n    audit.data[\"security_scan\"] = security_report\n    audit.data[\"document_integrity\"] = integrity_report\n    audit.data[\"ai_blocked_by_security\"] = bool(use_ai and security_report[\"requires_review\"])\n\n    if security_report[\"requires_review\"] or integrity_report[\"requires_review\"]:\n        audit.findings.append(Finding(code=\"SECURITY_HOLD\", title=\"Security verification blocked payment\", description=\"Suspicious instructions or document modifications detected.\", severity=\"CRITICAL\", status=\"FAIL\"))\n        audit.status = \"FAIL\"\n\n    results.append(audit)")
]

updated = source
for old, new in changes:
    if updated.count(old) != 1:
        raise SystemExit("Patch stopped: expected code not found: " + old)
    updated = updated.replace(old, new, 1)

compile(updated, str(p), "exec")
p.with_suffix(".py.bak").write_text(source, encoding="utf-8")
p.write_text(updated, encoding="utf-8")
print("SECURITY INTEGRATION SUCCESSFUL")
