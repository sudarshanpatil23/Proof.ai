from pathlib import Path
import ast

p = Path("mcp_server.py")
s = p.read_text(encoding="utf-8-sig")
tree = ast.parse(s)

target = next(
    (n for n in tree.body
     if isinstance(n, ast.FunctionDef)
     and n.name == "audit_evidence"),
    None
)

if target is None:
    raise SystemExit("Audit tool not found")

lines = s.splitlines()

replacement = [
    'def audit_evidence(case_id: str) -> dict:',
    '    """Run independent evidence, financial and security audits."""',
    '    result = verify_case(get_case_folder(case_id), use_ai=False)',
    '    return result.agent_results[-1].model_dump(mode="json")'
]

lines[target.lineno - 1:target.end_lineno] = replacement
updated = "\n".join(lines) + "\n"

compile(updated, str(p), "exec")
p.with_suffix(".py.bak").write_text(s, encoding="utf-8")
p.write_text(updated, encoding="utf-8")

print("MCP AUDIT TOOL UPDATED")
