"""Agent 2: for every ask, checks the Knowledge Brain to see whether it's
already solved by a product setting (cheap) before anyone estimates it as
custom work (expensive). This is the step that stops the company quoting
custom-dev hours for something a checkbox already does."""
from app.knowledge_client import ask_knowledge_brain
from app.llm import structured_call
from app.models import Ask, SettingsCheck

SYSTEM = """You check whether a client's request can be satisfied by an existing \
product setting, using ONLY the provided help-center answer as evidence. If the \
help-center answer doesn't clearly describe a setting that does this, mark it as \
not solvable by an existing setting — do not guess."""


def check_ask_against_settings(ask: Ask) -> SettingsCheck:
    brain_response = ask_knowledge_brain(f"Does the product have a setting to: {ask.paraphrase}?")

    sources = brain_response.get("sources", [])
    source_url = sources[0]["url"] if sources else None

    result = structured_call(
        SYSTEM,
        (
            f"Client ask: {ask.paraphrase}\n\n"
            f"Knowledge Brain answer (confidence {brain_response.get('confidence', 0)}):\n"
            f"{brain_response.get('answer', '')}"
        ),
        SettingsCheck,
        max_tokens=500,
    )
    result.ask_id = ask.id
    result.source_article_url = source_url
    return result
