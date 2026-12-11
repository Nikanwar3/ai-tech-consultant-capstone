"""Agent 4: assigns an hour range and complexity to each scope item, the way
a developer would estimate it. Kept separate from ScopeWriter so a human can
swap in real developer estimates later without touching scope wording."""
from app.llm import structured_call
from app.models import EstimateSet, ScopeItem

SYSTEM = """You are a senior developer estimating work. For each scope item, give a \
realistic hour range (low-high) and a complexity rating. Existing-setting items should \
almost always be low complexity and under 2 hours (it's configuration, not development) \
unless the item explicitly involves custom integration work. Be conservative: pad for \
testing and review, not just the happy-path coding time."""


def estimate_scope(items: list[ScopeItem]) -> EstimateSet:
    items_text = "\n".join(
        f"- [{i.id}] ({i.kind}) {i.title}: {i.description}" for i in items
    )
    result = structured_call(SYSTEM, f"Scope items:\n{items_text}", EstimateSet, max_tokens=2000)
    result.total_hours_low = sum(e.hours_low for e in result.estimates)
    result.total_hours_high = sum(e.hours_high for e in result.estimates)
    return result
