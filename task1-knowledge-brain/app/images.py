"""Describe article screenshots with Claude's vision so their content is searchable.

Falls back to the <img alt="..."> text when no API key is configured or a
fetch/caption call fails, so indexing never hard-fails on a bad image.
"""
import base64

import httpx
from anthropic import Anthropic

from app.config import settings

_client: Anthropic | None = None


def _get_client() -> Anthropic | None:
    global _client
    if not settings.anthropic_api_key:
        return None
    if _client is None:
        _client = Anthropic(api_key=settings.anthropic_api_key)
    return _client


async def caption_image(src: str, alt: str, article_title: str) -> str:
    client = _get_client()
    if client is None:
        return alt or f"(screenshot in '{article_title}', no caption available)"

    try:
        async with httpx.AsyncClient() as http_client:
            resp = await http_client.get(src, timeout=20.0)
            resp.raise_for_status()
            content_type = resp.headers.get("content-type", "image/png").split(";")[0]
            if content_type not in ("image/png", "image/jpeg", "image/gif", "image/webp"):
                return alt or f"(screenshot in '{article_title}')"
            image_b64 = base64.standard_b64encode(resp.content).decode("utf-8")

        message = client.messages.create(
            model=settings.claude_model,
            max_tokens=200,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {"type": "base64", "media_type": content_type, "data": image_b64},
                        },
                        {
                            "type": "text",
                            "text": (
                                f"This screenshot is from a help-center article titled "
                                f"'{article_title}'. In 1-2 sentences, describe exactly what "
                                f"setting, screen, or step it shows, so a support bot can "
                                f"search for it later."
                            ),
                        },
                    ],
                }
            ],
        )
        return message.content[0].text.strip()
    except Exception:
        return alt or f"(screenshot in '{article_title}', caption failed)"
