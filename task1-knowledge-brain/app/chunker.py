"""Split article text (plus image captions) into overlapping chunks for embedding."""
from dataclasses import dataclass


@dataclass
class Chunk:
    text: str
    article_url: str
    article_title: str


def chunk_article(
    url: str,
    title: str,
    text: str,
    image_captions: list[str],
    chunk_size: int = 800,
    overlap: int = 120,
) -> list[Chunk]:
    full_text = text
    if image_captions:
        full_text += "\n\nImages in this article:\n" + "\n".join(f"- {c}" for c in image_captions)

    if len(full_text) <= chunk_size:
        return [Chunk(text=full_text, article_url=url, article_title=title)]

    chunks = []
    start = 0
    while start < len(full_text):
        end = start + chunk_size
        chunks.append(Chunk(text=full_text[start:end], article_url=url, article_title=title))
        start = end - overlap
        if start < 0 or end >= len(full_text):
            break
    return chunks
