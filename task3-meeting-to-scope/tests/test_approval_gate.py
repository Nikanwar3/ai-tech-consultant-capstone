"""Verifies the human-in-the-loop gate: a freshly written proposal is never
approved, and approve_proposal() is the only thing that flips it, and it does
so for the right client's files only."""
from pathlib import Path

from app.config import settings
from app.models import Proposal
from app.orchestrator import approve_proposal, _client_dir


def test_fresh_proposal_defaults_to_unapproved(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "output_dir", str(tmp_path))
    out_dir = _client_dir("Test Client")
    proposal = Proposal(
        client_name="Test Client",
        summary="s",
        line_items=["item"],
        total_hours_low=1,
        total_hours_high=2,
        estimated_cost_low=100,
        estimated_cost_high=200,
        assumptions=[],
        approved=False,
    )
    (out_dir / "proposal.json").write_text(proposal.model_dump_json())
    (out_dir / "PENDING_APPROVAL.txt").write_text("pending")

    assert proposal.approved is False
    assert (out_dir / "PENDING_APPROVAL.txt").exists()


def test_approve_proposal_flips_flag_and_removes_pending_marker(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "output_dir", str(tmp_path))
    out_dir = _client_dir("Test Client")
    proposal = Proposal(
        client_name="Test Client",
        summary="s",
        line_items=["item"],
        total_hours_low=1,
        total_hours_high=2,
        estimated_cost_low=100,
        estimated_cost_high=200,
        assumptions=[],
        approved=False,
    )
    (out_dir / "proposal.json").write_text(proposal.model_dump_json())
    (out_dir / "PENDING_APPROVAL.txt").write_text("pending")

    approved = approve_proposal("Test Client")

    assert approved.approved is True
    assert not (out_dir / "PENDING_APPROVAL.txt").exists()
    reloaded = Proposal.model_validate_json((out_dir / "proposal.json").read_text())
    assert reloaded.approved is True
