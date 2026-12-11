from app.chunker import chunk_article


def test_short_article_is_single_chunk():
    chunks = chunk_article("http://x/a", "Title", "short text", [])
    assert len(chunks) == 1
    assert chunks[0].text == "short text"


def test_long_article_is_split_with_overlap():
    text = "a" * 2000
    chunks = chunk_article("http://x/a", "Title", text, [], chunk_size=800, overlap=120)
    assert len(chunks) > 1
    # overlap: the tail of one chunk should reappear at the head of the next
    assert chunks[0].text[-120:] == chunks[1].text[:120]


def test_image_captions_are_appended():
    chunks = chunk_article("http://x/a", "Title", "body", ["a screenshot of settings"])
    assert "a screenshot of settings" in chunks[0].text
