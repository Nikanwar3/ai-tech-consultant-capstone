"""RAG answer generation: retrieve chunks, ask Claude to answer strictly from
them, estimate confidence, and escalate to a human when confidence is low."""
from anthropic import Anthropic

from app.config import settings
from app.escalation import create_escalation
from app.models import AskResponse, Source
from app.vectorstore import query as vector_query

_client: Anthropic | None = None


def _get_client() -> Anthropic | None:
    global _client
    if not settings.anthropic_api_key:
        return None
    if _client is None:
        _client = Anthropic(api_key=settings.anthropic_api_key)
    return _client


def _distance_to_confidence(distances: list[float]) -> float:
    """Chroma returns a cosine distance (0 = identical, higher = less similar).
    Map the best match to a rough 0-1 confidence score."""
    if not distances:
        return 0.0
    best = min(distances)
    return max(0.0, 1.0 - best)


SYSTEM_PROMPT = """You are a support assistant for a software product. Answer the \
user's question using ONLY the provided help-center excerpts. If the excerpts \
don't contain the answer, say so plainly instead of guessing. Be concise and \
factual. Do not invent URLs, settings, or behavior not in the excerpts."""


def answer_question(question: str, top_k: int = 5) -> AskResponse:
    hits = vector_query(question, top_k=top_k)
    confidence = _distance_to_confidence([h["distance"] for h in hits])

    sources = [
        Source(title=h["title"], url=h["url"], snippet=h["text"][:220])
        for h in hits
    ]

    if not hits:
        escalation_id = create_escalation(question)
        return AskResponse(
            answer="I don't have any indexed article that covers this yet. I've flagged it for a human expert.",
            confidence=0.0,
            sources=[],
            escalated=True,
            escalation_id=escalation_id,
        )

    context = "\n\n---\n\n".join(
        f"[{h['title']}]({h['url']}):\n{h['text']}" for h in hits
    )

    client = _get_client()
    if client is None:
        # No API key configured: return the best-matching excerpt directly
        # rather than failing the request outright.
        answer = f"(No ANTHROPIC_API_KEY configured — returning the closest matching excerpt.)\n\n{hits[0]['text'][:500]}"
    else:
        message = client.messages.create(
            model=settings.claude_model,
            max_tokens=500,
            system=SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": f"Help-center excerpts:\n\n{context}\n\nQuestion: {question}",
                }
            ],
        )
        answer = message.content[0].text.strip()

    escalated = confidence < settings.confidence_threshold
    escalation_id = create_escalation(question) if escalated else None

    return AskResponse(
        answer=answer,
        confidence=round(confidence, 3),
        sources=sources,
        escalated=escalated,
        escalation_id=escalation_id,
    )
