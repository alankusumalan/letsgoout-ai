"""Rule-based offline checks. These metrics are NOT customer conversion or ML accuracy."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from product_matcher import infer_preferences, load_catalog, recommend

SCENARIOS = [
    {"name": "rain_hike_owns_shoes", "message": "Rainy day hiking with a budget of 1.5 million IDR. I already have shoes.", "budget": 1_500_000, "exclude": "footwear", "weather": "rain"},
    {"name": "camping_budget", "message": "Camping trip with a budget of 2 million IDR", "budget": 2_000_000},
    {"name": "zero_budget", "message": "Day hiking, budget 0", "budget": 0},
    {"name": "city_walk", "message": "City walk with a budget of 400000 IDR", "budget": 400_000},
    {"name": "cold_hike", "message": "A cold day hike, budget IDR 2,000,000", "budget": 2_000_000, "weather": "cold"},
    {"name": "trail_running", "message": "Trail running, budget 1.2 million IDR", "budget": 1_200_000},
]


def evaluate() -> dict:
    catalog = load_catalog()
    results = []
    for s in SCENARIOS:
        prefs = infer_preferences(s["message"])
        budget = prefs["budget"] if prefs["budget"] is not None else s["budget"]
        r = recommend(catalog, activity=prefs["activity"], weather=prefs["weather"], budget=budget, owned=prefs["owned"])
        checks = {
            "budget_respected": r["total"] <= s["budget"],
            "correct_activity": all(prefs["activity"] in p["activities"] for p in r["products"]),
            "no_duplicate_categories": len({p["category"] for p in r["products"]}) == len(r["products"]),
            "correct_weather": not s.get("weather") or prefs["weather"] == s["weather"],
            "owned_excluded": not s.get("exclude") or all(p["category"] != s["exclude"] for p in r["products"]),
        }
        results.append({"scenario": s["name"], "checks": checks, "passed": all(checks.values()), "product_count": len(r["products"]), "total_idr": r["total"]})
    passed = sum(r["passed"] for r in results)
    return {
        "project": "LetsGoOut AI 0.4",
        "evaluation_type": "deterministic_rule_checks_not_model_accuracy",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "scenarios": len(results), "passed": passed,
        "pass_rate": passed / len(results), "results": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="artifacts/evaluation.json")
    args = parser.parse_args()
    report = evaluate()
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Scenario checks: {report['passed']}/{report['scenarios']} passed; report: {path}")
    if report["passed"] != report["scenarios"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
