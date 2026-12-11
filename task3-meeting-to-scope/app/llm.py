"""Shared helper: call Claude and force a structured JSON response matching a
pydantic schema, using a single-tool tool_choice (more reliable than asking
the model to "return JSON" in prose)."""
from typing import TypeVar

from anthropic import Anthropic
from pydantic import BaseModel

from app.config import settings

T = TypeVar("T", bound=BaseModel)

_client: Anthropic | None = None


def _get_client() -> Anthropic:
    global _client
    if not settings.anthropic_api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY is not set. Task 3's agents call Claude to turn "
            "transcripts into a scope of work; add your key to .env to run them."
        )
    if _client is None:
        _client = Anthropic(api_key=settings.anthropic_api_key)
    return _client


def structured_call(system: str, user: str, schema: type[T], max_tokens: int = 2000) -> T:
    client = _get_client()
    tool_name = schema.__name__

    message = client.messages.create(
        model=settings.claude_model,
        max_tokens=max_tokens,
        system=system,
        tools=[
            {
                "name": tool_name,
                "description": f"Return the result as a {tool_name}.",
                "input_schema": schema.model_json_schema(),
            }
        ],
        tool_choice={"type": "tool", "name": tool_name},
        messages=[{"role": "user", "content": user}],
    )

    for block in message.content:
        if block.type == "tool_use" and block.name == tool_name:
            return schema.model_validate(block.input)

    raise RuntimeError(f"Claude did not return a {tool_name} tool call")
