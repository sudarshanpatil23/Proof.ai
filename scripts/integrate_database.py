from pathlib import Path

p = Path("main.py")
source = p.read_text(encoding="utf-8-sig")

if "from core.database import" in source:
    raise SystemExit("Database already integrated")

old = "        return verify_case(folder, use_ai=request.use_ai)"
new = "        result = verify_case(folder, use_ai=request.use_ai)\n        save_verification(result)\n        return result"

if source.count(old) != 1:
    raise SystemExit("Patch stopped: verification code not found")

updated = source.replace(old, new, 1)
updated = "from core.database import save_verification, list_verifications, get_verification\n" + updated

updated += """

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
"""

compile(updated, str(p), "exec")
p.with_suffix(".py.bak").write_text(source, encoding="utf-8")
p.write_text(updated, encoding="utf-8")
print("DATABASE API INTEGRATION SUCCESSFUL")
