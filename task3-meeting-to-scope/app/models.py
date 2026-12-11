from typing import Literal
from pydantic import BaseModel


class Ask(BaseModel):
    """One raw thing the client asked for, extracted from the transcript."""
    id: str
    raw_quote: str
    paraphrase: str
    speaker: str


class ClarifyingQuestion(BaseModel):
    ask_id: str
    question: str
    why_it_matters: str


class TranscriptAnalysis(BaseModel):
    client_name: str
    asks: list[Ask]
    clarifying_questions: list[ClarifyingQuestion]
    meeting_summary: str


class SettingsCheck(BaseModel):
    ask_id: str
    solvable_with_existing_setting: bool
    setting_explanation: str
    source_article_url: str | None = None


class ScopeItem(BaseModel):
    id: str
    ask_id: str
    title: str
    description: str
    kind: Literal["existing_setting", "custom_build"]
    depends_on: list[str] = []


class ScopeOfWork(BaseModel):
    client_name: str
    items: list[ScopeItem]
    out_of_scope_notes: list[str] = []


class Estimate(BaseModel):
    scope_item_id: str
    hours_low: float
    hours_high: float
    complexity: Literal["low", "medium", "high"]
    rationale: str


class EstimateSet(BaseModel):
    estimates: list[Estimate]
    total_hours_low: float
    total_hours_high: float


class Proposal(BaseModel):
    client_name: str
    summary: str
    line_items: list[str]
    total_hours_low: float
    total_hours_high: float
    estimated_cost_low: float
    estimated_cost_high: float
    assumptions: list[str]
    approved: bool = False


class ChangeItem(BaseModel):
    scope_item_id: str | None
    change_type: Literal["new", "changed", "removed", "unchanged", "out_of_scope_extra"]
    description: str


class ScopeDiff(BaseModel):
    client_name: str
    changes: list[ChangeItem]
    summary: str
