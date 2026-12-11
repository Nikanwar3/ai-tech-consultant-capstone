from typing import Optional
from pydantic import BaseModel


class AskRequest(BaseModel):
    question: str
    top_k: int = 5


class Source(BaseModel):
    title: str
    url: str
    snippet: str


class AskResponse(BaseModel):
    answer: str
    confidence: float
    sources: list[Source]
    escalated: bool
    escalation_id: Optional[str] = None


class ResolveEscalationRequest(BaseModel):
    answer: str


class Escalation(BaseModel):
    id: str
    question: str
    status: str  # open | resolved
    created_at: str
    resolved_answer: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    articles_indexed: int
    last_refresh: Optional[str]


class RefreshSummary(BaseModel):
    added: int
    updated: int
    removed: int
    unchanged: int
    ran_at: str
