"""Compares candidate Claude models on the settings-check classification step
(the cheapest, highest-volume call in the pipeline, so the one most worth
running on a smaller model) for cost, speed, and accuracy.

    python -m evals.compare_models
"""
import csv
import json
import time
from pathlib import Path

from app.agents.settings_checker import check_ask_against_settings
from app.config import settings
from app.models import Ask

CASES_PATH = Path(__file__).parent / "cases.json"
RESULTS_PATH = Path(__file__).parent / "model_comparison.csv"

PRICING = {
    "claude-haiku-4-5": (1.00, 5.00),
    "claude-sonnet-5": (2.00, 10.00),
    "claude-opus-5": (5.00, 25.00),
}
CANDIDATE_MODELS = ["claude-haiku-4-5", "claude-sonnet-5", "claude-opus-5"]


def run():
    cases = json.loads(CASES_PATH.read_text())
    rows = []
    original_model = settings.claude_model

    try:
        for model in CANDIDATE_MODELS:
            settings.claude_model = model
            for c in cases:
                ask = Ask(id=c["id"], raw_quote=c["ask"], paraphrase=c["ask"], speaker="client")
                start = time.perf_counter()
                result = check_ask_against_settings(ask)
                latency = time.perf_counter() - start

                predicted_kind = (
                    "existing_setting" if result.solvable_with_existing_setting else "custom_build"
                )
                rows.append({
                    "model": model,
                    "id": c["id"],
                    "correct": predicted_kind == c["expect_kind"],
                    "latency_s": round(latency, 2),
                })
    finally:
        settings.claude_model = original_model

    with open(RESULTS_PATH, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    for model in CANDIDATE_MODELS:
        model_rows = [r for r in rows if r["model"] == model]
        correct = sum(1 for r in model_rows if r["correct"])
        avg_latency = sum(r["latency_s"] for r in model_rows) / len(model_rows)
        print(f"{model}: accuracy={correct}/{len(model_rows)} avg_latency={avg_latency:.2f}s")
    print(f"Full results in {RESULTS_PATH}")
    print("Note: this script doesn't capture token usage from structured_call's "
          "current return type; cross-reference with Task 1's compare_models.py "
          "output or extend structured_call to return usage for exact cost figures.")


if __name__ == "__main__":
    run()
