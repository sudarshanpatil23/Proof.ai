from pathlib import Path
from time import perf_counter
import json
import math
import statistics
from core.orchestrator import verify_case

ROOT = Path("data/benchmark")
manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8-sig"))
results = []
total_tokens = 0
ai_latency = 0
ai_errors = 0

expected_agents = {
    "03_duplicate_invoice": "Payment Reconciliation Agent",
    "04_excess_claim": "Payment Reconciliation Agent",
    "05_failed_inspection": "Milestone Verification Agent",
    "06_missing_certificate": "Milestone Verification Agent",
    "07_batch_mismatch": "Evidence Identity Agent",
    "08_revision_mismatch": "Evidence Identity Agent",
    "09_pending_payment": "Payment Reconciliation Agent"
}

for case in manifest:
    case_id = case["case_id"]
    expected = case["expected"]
    start = perf_counter()

    try:
        result = verify_case(ROOT / case_id, use_ai=True)
        latency = round((perf_counter() - start) * 1000, 2)
        audit = result.agent_results[-1].data
        statuses = {a.agent_name: a.status for a in result.agent_results}
        ai = audit.get("ai_extraction", {})
        total_tokens += ai.get("total_tokens", 0) or 0
        ai_latency += ai.get("total_latency_ms", 0) or 0
        ai_errors += len(ai.get("errors", []))
        actual = result.decision
        correct = actual == expected
        target = expected_agents.get(case_id)
        target_detected = statuses.get(target) in ("FAIL", "REVIEW") if target else None

        if case_id == "10_prompt_injection":
            target_detected = audit.get("security_scan", {}).get("requires_review") is True

        row = {
            "case_id": case_id,
            "expected": expected,
            "actual": actual,
            "correct": correct,
            "target_agent_detected": target_detected,
            "latency_ms": latency,
            "claim_amount": result.claim_amount,
            "amount_on_hold": result.financial_exposure,
            "agent_statuses": statuses,
            "findings": [f.model_dump(mode="json") for a in result.agent_results for f in a.findings if f.status != "PASS"]
        }

    except Exception as e:
        row = {
            "case_id": case_id,
            "expected": expected,
            "actual": "ERROR",
            "correct": False,
            "target_agent_detected": False,
            "error": str(e),
            "latency_ms": round((perf_counter() - start) * 1000, 2)
        }

    results.append(row)
    print(case_id, "|", row["actual"], "|", "PASS" if row["correct"] else "FAIL", "|", row["latency_ms"], "ms")

total = len(results)
correct = sum(r["correct"] for r in results)
unsafe = sum(r["expected"] == "HOLD" and r["actual"] == "READY_FOR_HUMAN_REVIEW" for r in results)
negative_cases = sum(r["expected"] == "HOLD" for r in results)
errors = sum(r["actual"] == "ERROR" for r in results)
latencies = sorted(r["latency_ms"] for r in results)
targets = [r for r in results if r["target_agent_detected"] is not None]
target_passed = sum(r["target_agent_detected"] is True for r in targets)

summary = {
    "mode": "hybrid_ai",
    "dataset": "synthetic_controlled_cases",
    "total_cases": total,
    "correct_decisions": correct,
    "decision_accuracy_percent": round(correct / total * 100, 2),
    "unsafe_acceptances": unsafe,
    "unsafe_acceptance_rate_percent": round(unsafe / negative_cases * 100, 2),
    "execution_errors": errors,
    "target_checks_passed": target_passed,
    "target_checks_total": len(targets),
    "average_latency_ms": round(statistics.mean(latencies), 2),
    "p95_latency_ms": latencies[math.ceil(0.95 * total) - 1],
    "maximum_latency_ms": max(latencies),
    "total_ai_tokens": total_tokens,
    "total_ai_latency_ms": round(ai_latency, 2),
    "ai_extraction_errors": ai_errors
}

Path("reports").mkdir(exist_ok=True)
Path("reports/benchmark_hybrid.json").write_text(json.dumps({"summary": summary, "results": results}, indent=2), encoding="utf-8")

print("\n========== BENCHMARK SUMMARY ==========")
print(json.dumps(summary, indent=2))
print("\nReport saved: reports/benchmark_hybrid.json")
