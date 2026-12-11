"""Thin HTTP client for Task 1's Knowledge Brain API. We only ever call the
documented /ask endpoint (see ../docs/task1-api-contract.md) — never import
Task 1's code directly."""
import httpx

from app.config import settings


def ask_knowledge_brain(question: str, top_k: int = 3) -> dict:
    """Returns a dict matching Task 1's AskResponse shape. On any failure
    (brain not running, network error) returns a safe "unknown" fallback so
    the pipeline can still proceed and flag the item as needing a human
    decision rather than crashing."""
    try:
        resp = httpx.post(
            f"{settings.knowledge_brain_url}/ask",
            json={"question": question, "top_k": top_k},
            timeout=15.0,
        )
        resp.raise_for_status()
        return resp.json()
    except Exception as exc:
        return {
            "answer": f"(Knowledge Brain unreachable: {exc})",
            "confidence": 0.0,
            "sources": [],
            "escalated": True,
            "escalation_id": None,
        }
