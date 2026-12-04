from pathlib import Path
p = Path("static/index.html")
s = p.read_text(encoding="utf-8-sig")
css = "<style>body > section.panel{max-width:1244px;width:calc(100% - 56px);margin:18px auto}.historyrow p{margin:6px 0}.auditbox h2{font-size:16px}</style>"
s = s.replace("</body>", css + "</body>", 1)
p.write_text(s, encoding="utf-8")
print("DASHBOARD ALIGNMENT FIXED")
