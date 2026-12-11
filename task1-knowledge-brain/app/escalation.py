"""Human-in-the-loop escalation store (sqlite). When the brain can't answer
confidently, it opens a row here; once a human resolves it, the answer is
written back into the vector store so the same question is answered directly
next time."""
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from app.chunker import chunk_article
from app.config import settings
from app.vectorstore import upsert_article_chunks


def _init_db(path: str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS escalations (
                id TEXT PRIMARY KEY,
                question TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                resolved_answer TEXT
            )
            """
        )


_init_db(settings.sqlite_path)


@contextmanager
def _conn():
    conn = sqlite3.connect(settings.sqlite_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def create_escalation(question: str) -> str:
    escalation_id = str(uuid.uuid4())
    with _conn() as conn:
        conn.execute(
            "INSERT INTO escalations (id, question, status, created_at) VALUES (?, ?, 'open', ?)",
            (escalation_id, question, datetime.now(timezone.utc).isoformat()),
        )
    return escalation_id


def list_escalations(status: str | None = None) -> list[dict]:
    with _conn() as conn:
        if status:
            rows = conn.execute("SELECT * FROM escalations WHERE status = ?", (status,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM escalations").fetchall()
        return [dict(r) for r in rows]


def get_escalation(escalation_id: str) -> dict | None:
    with _conn() as conn:
        row = conn.execute("SELECT * FROM escalations WHERE id = ?", (escalation_id,)).fetchone()
        return dict(row) if row else None


def resolve_escalation(escalation_id: str, answer: str) -> bool:
    escalation = get_escalation(escalation_id)
    if not escalation:
        return False

    with _conn() as conn:
        conn.execute(
            "UPDATE escalations SET status = 'resolved', resolved_answer = ? WHERE id = ?",
            (answer, escalation_id),
        )

    # Feed the human answer back into memory as a small, high-trust document.
    pseudo_url = f"human-answer://{escalation_id}"
    chunks = chunk_article(
        url=pseudo_url,
        title=f"Human answer: {escalation['question'][:60]}",
        text=f"Q: {escalation['question']}\nA: {answer}",
        image_captions=[],
    )
    upsert_article_chunks(pseudo_url, chunks[0].article_title, chunks)
    return True
