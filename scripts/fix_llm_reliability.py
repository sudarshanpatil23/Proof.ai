from pathlib import Path
p = Path("core/llm.py")
s = p.read_text(encoding="utf-8-sig")

if "def generate_with_retry(" in s:
    raise SystemExit("Retry already implemented")

old = "client.models.generate_content("
if s.count(old) != 1:
    raise SystemExit("Patch stopped: unexpected LLM code")

s = s.replace(old, "generate_with_retry(client, ", 1)

helper = """
import time
from google.genai import errors

def generate_with_retry(client, **kwargs):
    for attempt in range(3):
        try:
            return client.models.generate_content(**kwargs)
        except errors.APIError as exc:
            code = getattr(exc, "code", None)
            if code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise
            time.sleep(2 ** (attempt + 1))
"""

updated = helper + "\n" + s
compile(updated, str(p), "exec")
p.with_suffix(".retry.bak").write_text(s.replace("generate_with_retry(client, ", old, 1), encoding="utf-8")
p.write_text(updated, encoding="utf-8")
print("GEMINI RETRY MECHANISM READY")
