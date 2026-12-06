import json
from pathlib import Path
from agents.orchestrator import run_concierge_turn

BASE_DIR = Path(__file__).resolve().parent


def run_evaluation() -> dict:
    scenarios = json.loads((BASE_DIR / "scenarios.json").read_text(encoding="utf-8"))
    results = []
    passed = 0

    for item in scenarios:
        out = run_concierge_turn(
            user_message=item["prompt"],
            session_id=f"eval_s_{item['id']}",
            pending_action={"action_type": "book_service", "provider_id": "PRV-1", "provider_name": "Demo", "service_name": "Electrician", "date": "2026-12-07", "slot": "10:00 AM"} if item["id"] == 8 else None,
        )
        resp_low = out["response"].lower()
        ok = all(tok.lower() in resp_low for tok in item["expected_contains"])
        if ok:
            passed += 1
        results.append({
            "id": item["id"],
            "prompt": item["prompt"],
            "passed": ok,
            "response_preview": out["response"][:220],
        })

    pass_rate = (passed / len(scenarios)) * 100 if scenarios else 0.0
    report = {
        "total": len(scenarios),
        "passed": passed,
        "failed": len(scenarios) - passed,
        "pass_rate_pct": round(pass_rate, 1),
        "results": results,
    }
    (BASE_DIR / "eval_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = run_evaluation()
    print(f"Passed: {rep['passed']}/{rep['total']} ({rep['pass_rate_pct']}%)")
    for r in rep["results"]:
        print(f"[{'PASS' if r['passed'] else 'FAIL'}] #{r['id']}: {r['prompt']} -> {r['response_preview']}")