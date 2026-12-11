"""Agent 3: turns the client's loose asks + the settings-check results into
concrete scope-of-work line items a developer could actually pick up."""
from app.llm import structured_call
from app.models import Ask, ScopeOfWork, SettingsCheck

SYSTEM = """You are a senior consultant writing a scope of work. Turn each client ask \
into one or more precise, actionable scope items a developer could estimate without \
further questions. If an ask is already solved by an existing product setting (see the \
settings-check notes), write a scope item of kind "existing_setting" describing the \
configuration steps instead of custom work — this is cheaper for the client and you \
must not invent custom-build work when a setting already covers it. Flag genuinely \
out-of-scope chatter (small talk, unrelated asides) in out_of_scope_notes instead of \
turning it into a scope item."""


def write_scope(client_name: str, asks: list[Ask], settings_checks: list[SettingsCheck]) -> ScopeOfWork:
    checks_by_ask = {c.ask_id: c for c in settings_checks}
    asks_text = "\n".join(
        f"- [{a.id}] {a.paraphrase} (quote: \"{a.raw_quote}\")\n"
        f"  settings-check: solvable_with_existing_setting="
        f"{checks_by_ask[a.id].solvable_with_existing_setting if a.id in checks_by_ask else 'unknown'}, "
        f"{checks_by_ask[a.id].setting_explanation if a.id in checks_by_ask else ''}"
        for a in asks
    )
    return structured_call(
        SYSTEM,
        f"Client: {client_name}\n\nAsks with settings-check results:\n{asks_text}",
        ScopeOfWork,
        max_tokens=3000,
    )
