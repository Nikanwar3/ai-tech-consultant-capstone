"""Agent 6: compares a new scope (from a follow-up meeting) against the
previously approved scope. Only runs on the second+ meeting for a client.
Takes the two compact ScopeOfWork objects, not raw transcripts — this is the
other half of our long-context handling: we never re-feed old transcripts,
only their distilled scope."""
from app.llm import structured_call
from app.models import ScopeDiff, ScopeOfWork

SYSTEM = """You compare two scopes of work for the same client: the previously approved \
one, and a new one derived from a follow-up meeting. For every item, classify it as: \
"unchanged" (same ask, same item), "changed" (same ask but the item's details shifted), \
"new" (a genuinely new ask that wasn't there before), or "out_of_scope_extra" (a new ask \
that falls outside what was already agreed and should be quoted as additional work, not \
folded in for free). Removed items (in the old scope but gone from the new one) should \
be listed with change_type "removed". Be conservative about "unchanged" — only use it \
when nothing meaningful changed."""


def diff_scopes(previous: ScopeOfWork, updated: ScopeOfWork) -> ScopeDiff:
    prev_text = "\n".join(f"- [{i.id}] {i.title}: {i.description} ({i.kind})" for i in previous.items)
    new_text = "\n".join(f"- [{i.id}] {i.title}: {i.description} ({i.kind})" for i in updated.items)
    return structured_call(
        SYSTEM,
        (
            f"Client: {updated.client_name}\n\n"
            f"Previously approved scope:\n{prev_text}\n\n"
            f"New scope from follow-up meeting:\n{new_text}"
        ),
        ScopeDiff,
        max_tokens=2000,
    )
