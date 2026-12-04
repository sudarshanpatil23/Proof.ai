from pathlib import Path
p = Path("static/index.html")
source = p.read_text(encoding="utf-8-sig")
extension = Path("static/dashboard_extension.html").read_text(encoding="utf-8-sig")
if "id=" + chr(34) + "securityPanel" + chr(34) in source:
    raise SystemExit("Dashboard already upgraded")
if source.count("</body>") != 1:
    raise SystemExit("Unexpected HTML structure")
source = source.replace("r.agent_results.find(a=>a.agent_name===" + chr(39) + "Independent Audit Agent" + chr(39) + ")?.data", "r.agent_results.at(-1)?.data")
source = source.replace("</body>", extension + "</body>", 1)
p.write_text(source, encoding="utf-8")
print("DASHBOARD V2 UPGRADE SUCCESSFUL")
