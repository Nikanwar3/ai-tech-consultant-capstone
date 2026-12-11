"""Wires the six agents into one pipeline: transcript -> analysis -> settings
check -> scope -> estimates -> proposal -> (diff, if this is a follow-up).

Nothing reaches a client automatically. run_pipeline() always writes the
proposal with approved=False and a PENDING_APPROVAL.txt marker; only
approve_proposal() flips it, and that's a separate, explicit human action
(see main.py's `approve` command).
"""
import json
from pathlib import Path

from app.agents.diff_agent import diff_scopes
from app.agents.estimator import estimate_scope
from app.agents.proposal_writer import write_proposal
from app.agents.scope_writer import write_scope
from app.agents.settings_checker import check_ask_against_settings
from app.agents.transcript_analyst import analyze_transcript
from app.config import settings
from app.models import Proposal, ScopeOfWork


def _client_dir(client_name: str) -> Path:
    safe = client_name.strip().replace(" ", "_").lower()
    d = Path(settings.output_dir) / safe
    d.mkdir(parents=True, exist_ok=True)
    return d


def run_pipeline(transcript_path: str, client_name_hint: str = "") -> dict:
    transcript = Path(transcript_path).read_text()

    analysis = analyze_transcript(transcript, client_name_hint)
    client_name = analysis.client_name or client_name_hint or "unknown_client"
    out_dir = _client_dir(client_name)

    settings_checks = [check_ask_against_settings(ask) for ask in analysis.asks]
    scope = write_scope(client_name, analysis.asks, settings_checks)
    estimates = estimate_scope(scope.items)
    proposal = write_proposal(scope, estimates)

    (out_dir / "analysis.json").write_text(analysis.model_dump_json(indent=2))
    (out_dir / "settings_checks.json").write_text(
        json.dumps([c.model_dump() for c in settings_checks], indent=2)
    )
    (out_dir / "scope.json").write_text(scope.model_dump_json(indent=2))
    (out_dir / "estimates.json").write_text(estimates.model_dump_json(indent=2))
    (out_dir / "proposal.json").write_text(proposal.model_dump_json(indent=2))
    (out_dir / "proposal.md").write_text(_render_proposal_md(proposal))
    (out_dir / "PENDING_APPROVAL.txt").write_text(
        "This proposal has NOT been sent to the client. Run:\n"
        f"  python -m app.main approve {client_name}\n"
        "to approve it before sending.\n"
    )

    diff = None
    previous_scope_path = out_dir.parent / f"_previous_{out_dir.name}_scope.json"
    if previous_scope_path.exists():
        previous_scope = ScopeOfWork.model_validate_json(previous_scope_path.read_text())
        diff = diff_scopes(previous_scope, scope)
        (out_dir / "diff.json").write_text(diff.model_dump_json(indent=2))

    return {
        "client_name": client_name,
        "out_dir": str(out_dir),
        "analysis": analysis,
        "scope": scope,
        "estimates": estimates,
        "proposal": proposal,
        "diff": diff,
    }


def approve_proposal(client_name: str) -> Proposal:
    out_dir = _client_dir(client_name)
    proposal_path = out_dir / "proposal.json"
    if not proposal_path.exists():
        raise FileNotFoundError(f"No proposal found for {client_name} at {proposal_path}")

    proposal = Proposal.model_validate_json(proposal_path.read_text())
    proposal.approved = True
    proposal_path.write_text(proposal.model_dump_json(indent=2))
    (out_dir / "proposal.md").write_text(_render_proposal_md(proposal))
    (out_dir / "PENDING_APPROVAL.txt").unlink(missing_ok=True)

    # Snapshot the approved scope so the next meeting's diff has something to compare against.
    scope_path = out_dir / "scope.json"
    if scope_path.exists():
        previous_scope_path = out_dir.parent / f"_previous_{out_dir.name}_scope.json"
        previous_scope_path.write_text(scope_path.read_text())

    return proposal


def _render_proposal_md(proposal: Proposal) -> str:
    status = "APPROVED — ready to send" if proposal.approved else "PENDING HUMAN APPROVAL — do not send"
    lines = [
        f"# Proposal for {proposal.client_name}",
        f"\n**Status:** {status}\n",
        f"## Summary\n{proposal.summary}\n",
        "## What we'll build",
    ]
    lines += [f"- {item}" for item in proposal.line_items]
    lines += [
        f"\n## Estimate\n{proposal.total_hours_low}-{proposal.total_hours_high} hours "
        f"(${proposal.estimated_cost_low:,.2f}-${proposal.estimated_cost_high:,.2f})\n",
        "## Assumptions",
    ]
    lines += [f"- {a}" for a in proposal.assumptions]
    return "\n".join(lines) + "\n"
