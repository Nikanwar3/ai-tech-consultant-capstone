from unittest.mock import patch

from app.agents.settings_checker import check_ask_against_settings
from app.models import Ask, SettingsCheck


def test_settings_checker_attaches_ask_id_and_source_url():
    ask = Ask(id="a1", raw_quote="can we change the currency", paraphrase="let members change displayed currency", speaker="Dana")

    fake_brain_response = {
        "answer": "Yes, under Settings > Localization > Currency.",
        "confidence": 0.9,
        "sources": [{"title": "Currency settings", "url": "https://support.example.com/a/1", "snippet": "..."}],
        "escalated": False,
        "escalation_id": None,
    }
    fake_llm_result = SettingsCheck(
        ask_id="placeholder",
        solvable_with_existing_setting=True,
        setting_explanation="Members can change currency under Settings > Localization.",
    )

    with patch("app.agents.settings_checker.ask_knowledge_brain", return_value=fake_brain_response), \
         patch("app.agents.settings_checker.structured_call", return_value=fake_llm_result):
        result = check_ask_against_settings(ask)

    assert result.ask_id == "a1"
    assert result.solvable_with_existing_setting is True
    assert result.source_article_url == "https://support.example.com/a/1"
