"""Agent 5: turns the scope + estimates into a short, client-ready proposal.
Nothing produced here is sent to a client automatically — see orchestrator.py,
where `approved` stays False until a human explicitly approves it."""
from app.config import settings
from app.llm import structured_call
from app.models import EstimateSet, Proposal, ScopeOfWork

SYSTEM = """You write client-ready proposals. Plain English, short sentences, no jargon. \
Say what will be built and why it solves what the client asked for. List assumptions \
explicitly (these protect the company if the client later asks for more)."""


def write_proposal(scope: ScopeOfWork, estimates: EstimateSet) -> Proposal:
    scope_text = "\n".join(f"- {i.title}: {i.description} ({i.kind})" for i in scope.items)
    proposal = structured_call(
        SYSTEM,
        (
            f"Client: {scope.client_name}\n\nScope:\n{scope_text}\n\n"
            f"Total estimated hours: {estimates.total_hours_low}-{estimates.total_hours_high}\n"
            f"Out-of-scope notes: {scope.out_of_scope_notes}"
        ),
        Proposal,
        max_tokens=2000,
    )
    proposal.total_hours_low = estimates.total_hours_low
    proposal.total_hours_high = estimates.total_hours_high
    proposal.estimated_cost_low = round(estimates.total_hours_low * settings.hourly_rate_usd, 2)
    proposal.estimated_cost_high = round(estimates.total_hours_high * settings.hourly_rate_usd, 2)
    proposal.approved = False  # a human must explicitly approve before this goes out
    return proposal
