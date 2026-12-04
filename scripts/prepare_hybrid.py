from pathlib import Path
p = Path("scripts/run_benchmark.py")
s = p.read_text(encoding="utf-8-sig")
s = s.replace("use_ai=False", "use_ai=True")
s = s.replace("deterministic_only", "hybrid_ai")
s = s.replace("benchmark_deterministic.json", "benchmark_hybrid.json")
s = s.replace("results = []", "results = []\ntotal_tokens = 0\nai_latency = 0\nai_errors = 0")
old = "        statuses = {a.agent_name: a.status for a in result.agent_results}"
new = old + "\n        ai = audit.get(\"ai_extraction\", {})\n        total_tokens += ai.get(\"total_tokens\", 0) or 0\n        ai_latency += ai.get(\"total_latency_ms\", 0) or 0\n        ai_errors += len(ai.get(\"errors\", []))"
assert old in s
s = s.replace(old, new, 1)
s = s.replace(chr(34) + "llm_api_calls" + chr(34) + ": 0", chr(34) + "total_ai_tokens" + chr(34) + ": total_tokens,\n    " + chr(34) + "total_ai_latency_ms" + chr(34) + ": round(ai_latency, 2),\n    " + chr(34) + "ai_extraction_errors" + chr(34) + ": ai_errors")
compile(s, "scripts/run_hybrid_benchmark.py", "exec")
Path("scripts/run_hybrid_benchmark.py").write_text(s, encoding="utf-8")
print("HYBRID BENCHMARK SCRIPT READY")
