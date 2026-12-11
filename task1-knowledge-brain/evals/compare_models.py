"""Compares candidate Claude models for answer generation on the same
retrieved context, to justify the model choice with real numbers (quality,
cost, speed) instead of a guess. Requires ANTHROPIC_API_KEY and an initial
ingest already done (the vector store must have content to retrieve).

    python -m evals.compare_models

Writes evals/model_comparison.csv. Pricing is per Anthropic's published
rates (USD per 1M tokens, input/output) as of this writing -- update
PRICING if rates change before you run this for your final write-up.
"""
import csv
import json
import time
from pathlib import Path

from anthropic import Anthropic

from app.config import settings
from app.vectorstore import query as vector_query

QUESTIONS_PATH = Path(__file__).parent / "questions.json"
RESULTS_PATH = Path(__file__).parent / "model_comparison.csv"

# USD per 1M tokens: (input, output). Sonnet 5 intro pricing applies through 2026-08-31.
PRICING = {
    "claude-haiku-4-5": (1.00, 5.00),
    "claude-sonnet-5": (2.00, 10.00),
    "claude-opus-5": (5.00, 25.00),
}

CANDIDATE_MODELS = ["claude-haiku-4-5", "claude-sonnet-5", "claude-opus-5"]

SYSTEM_PROMPT = """You are a support assistant for a software product. Answer the \
user's question using ONLY the provided help-center excerpts. If the excerpts \
don't contain the answer, say so plainly instead of guessing. Be concise and \
factual. Do not invent URLs, settings, or behavior not in the excerpts."""


def run():
    client = Anthropic(api_key=settings.anthropic_api_key)
    questions = json.loads(QUESTIONS_PATH.read_text())[:20]  # 20 questions x 3 models = 60 calls

    rows = []
    for q in questions:
        hits = vector_query(q["question"], top_k=5)
        context = "\n\n---\n\n".join(f"[{h['title']}]:\n{h['text']}" for h in hits)

        for model in CANDIDATE_MODELS:
            start = time.perf_counter()
            message = client.messages.create(
                model=model,
                max_tokens=500,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": f"Excerpts:\n{context}\n\nQuestion: {q['question']}"}],
            )
            latency = time.perf_counter() - start

            answer = message.content[0].text
            in_price, out_price = PRICING[model]
            cost = (message.usage.input_tokens / 1_000_000 * in_price) + (
                message.usage.output_tokens / 1_000_000 * out_price
            )
            keyword_hit = (
                any(k.lower() in answer.lower() for k in q["keywords"]) if q["keywords"] else None
            )

            rows.append({
                "question_id": q["id"],
                "model": model,
                "latency_s": round(latency, 2),
                "input_tokens": message.usage.input_tokens,
                "output_tokens": message.usage.output_tokens,
                "cost_usd": round(cost, 5),
                "keyword_hit": keyword_hit,
            })

    with open(RESULTS_PATH, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Ran {len(questions)} questions x {len(CANDIDATE_MODELS)} models = {len(rows)} calls")
    for model in CANDIDATE_MODELS:
        model_rows = [r for r in rows if r["model"] == model]
        avg_latency = sum(r["latency_s"] for r in model_rows) / len(model_rows)
        total_cost = sum(r["cost_usd"] for r in model_rows)
        checked = [r for r in model_rows if r["keyword_hit"] is not None]
        hit_rate = sum(1 for r in checked if r["keyword_hit"]) / len(checked) if checked else None
        print(
            f"{model}: avg_latency={avg_latency:.2f}s total_cost=${total_cost:.4f} "
            f"keyword_hit_rate={hit_rate}"
        )
    print(f"Full results in {RESULTS_PATH}")


if __name__ == "__main__":
    run()
