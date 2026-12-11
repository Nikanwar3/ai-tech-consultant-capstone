"""Agent 1: reads the raw transcript and extracts what the client actually
asked for, plus the clarifying questions a senior consultant would still need
answered. This is the only agent that ever sees the full raw transcript —
every later agent works off this agent's compact structured output, which is
how we handle long transcripts without blowing later agents' context."""
from app.llm import structured_call
from app.models import TranscriptAnalysis

SYSTEM = """You are a senior technical consultant sitting in on a client meeting. \
Clients speak loosely ("make the search better"); your job is to pull out every \
distinct thing they asked for, as a precise paraphrase, plus the question you'd \
still need to ask before you could scope it. Don't merge distinct asks together. \
Don't invent asks that weren't said."""

# A single Claude call comfortably handles a full meeting transcript (minutes
# to a couple of hours of talk, well under the model's context window). We
# only window/chunk if a transcript is unusually long, to keep this agent's
# own prompt a bounded size regardless of input.
MAX_CHARS_PER_CALL = 60_000


def _window(transcript: str, size: int, overlap: int) -> list[str]:
    if len(transcript) <= size:
        return [transcript]
    windows = []
    start = 0
    while start < len(transcript):
        end = start + size
        windows.append(transcript[start:end])
        start = end - overlap
        if start < 0 or end >= len(transcript):
            break
    return windows


def analyze_transcript(transcript: str, client_name_hint: str = "") -> TranscriptAnalysis:
    windows = _window(transcript, MAX_CHARS_PER_CALL, overlap=2_000)

    if len(windows) == 1:
        return structured_call(
            SYSTEM,
            f"Client (if named): {client_name_hint}\n\nTranscript:\n{windows[0]}",
            TranscriptAnalysis,
            max_tokens=3000,
        )

    # Long transcript: extract per-window, then ask Claude to merge+dedupe.
    partials = [
        structured_call(
            SYSTEM,
            f"Client (if named): {client_name_hint}\n\nTranscript part {i+1}/{len(windows)}:\n{w}",
            TranscriptAnalysis,
            max_tokens=3000,
        )
        for i, w in enumerate(windows)
    ]
    merged_asks = "\n".join(
        f"- [{a.id}] {a.paraphrase}" for p in partials for a in p.asks
    )
    return structured_call(
        "You are merging overlapping extracts from the same meeting transcript into one "
        "deduplicated analysis. Combine asks that are clearly the same thing; keep distinct asks separate.",
        f"Client: {client_name_hint}\n\nExtracted asks from overlapping transcript windows:\n{merged_asks}",
        TranscriptAnalysis,
        max_tokens=3000,
    )
