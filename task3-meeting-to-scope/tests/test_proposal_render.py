from app.models import Proposal
from app.orchestrator import _render_proposal_md


def _sample_proposal(approved: bool) -> Proposal:
    return Proposal(
        client_name="Acme",
        summary="We'll improve search and document the refund policy.",
        line_items=["Improve search ranking", "Document refund policy"],
        total_hours_low=10,
        total_hours_high=20,
        estimated_cost_low=1000,
        estimated_cost_high=2000,
        assumptions=["Existing hosting is unchanged."],
        approved=approved,
    )


def test_pending_proposal_says_do_not_send():
    md = _render_proposal_md(_sample_proposal(approved=False))
    assert "PENDING HUMAN APPROVAL" in md
    assert "do not send" in md


def test_approved_proposal_says_ready_to_send():
    md = _render_proposal_md(_sample_proposal(approved=True))
    assert "APPROVED" in md
    assert "ready to send" in md
