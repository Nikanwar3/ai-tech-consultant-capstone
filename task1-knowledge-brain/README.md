# Task 1 — Knowledge Brain

A memory and chatbot built from the Brilliant Directories Solution Center help center, kept fresh daily, with a clean HTTP API for Tasks 2 and 3.

## How it works

1. **Crawl** (`app/scraper.py`, `app/sitemap.py`): reads `support.brilliantdirectories.com/support/sitemap.xml`, crawls article pages with a small concurrency pool and a per-request delay, and saves progress after every page so a crash mid-crawl just resumes on the next run.
2. **Understand images** (`app/images.py`): each article's screenshots are captioned by Claude's vision input at ingest time, so a screenshot's content becomes searchable text alongside the article body.
3. **Chunk + index** (`app/chunker.py`, `app/vectorstore.py`): article text + image captions are split into overlapping chunks and embedded locally (sentence-transformers — no API key needed for retrieval) into a Chroma vector store.
4. **Answer** (`app/brain.py`): retrieves the top-k chunks for a question, asks Claude to answer strictly from them, and estimates confidence from retrieval distance. Low-confidence answers still return a best-effort answer but also open a human escalation.
5. **Learn from humans** (`app/escalation.py`): when a human resolves an escalation, their answer is indexed as a new, high-trust document — the next person asking the same question gets it directly.
6. **Stay fresh** (`app/refresh.py`): a daily job re-reads the sitemap, diffs against the last known state by URL + `lastmod`, and only re-crawls/re-indexes what changed. Removed articles are deleted from the vector store.

## API

See `../docs/task1-api-contract.md` for the full contract. Quick reference: `POST /ask`, `GET /escalations`, `POST /escalations/{id}/resolve`, `GET /health`, `POST /refresh`.

## Run it

```bash
pip install -r requirements.txt
cp .env.example .env   # add your ANTHROPIC_API_KEY

python -m scripts.initial_ingest   # one-time full crawl (can take a while — be polite to the server)
uvicorn app.main:app --reload      # starts the API + daily refresh scheduler, http://localhost:8000
```

Without an `ANTHROPIC_API_KEY`, `/ask` still retrieves real results from the vector store but returns the closest matching excerpt directly instead of a generated answer (clearly labeled as such) — useful for verifying the crawl/index pipeline without spending API calls.

## Tests

```bash
pytest
```

Covers chunking (including overlap correctness), sitemap parsing/filtering, and the confidence heuristic — all pure logic, no network or API key required. `evals/` has the quality/cost/speed harnesses, which do need a running server and a real key — see `EVALS.md` at the repo root.
