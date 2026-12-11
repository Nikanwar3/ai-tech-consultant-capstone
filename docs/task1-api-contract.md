# Task 1 — Knowledge Brain API contract

Base URL (local): `http://localhost:8000`

Tasks 2 and 3 call this API only. They never import Task 1's code.

## `POST /ask`

Ask the knowledge brain a question, get an answer grounded in the help center.

Request:
```json
{ "question": "How do I set up a refund policy?", "top_k": 5 }
```

Response:
```json
{
  "answer": "You can set refund rules under Settings > Payments > Refund Policy. ...",
  "confidence": 0.82,
  "sources": [
    { "title": "Refund Policy Settings", "url": "https://support.brilliantdirectories.com/support/solutions/articles/...", "snippet": "..." }
  ],
  "escalated": false,
  "escalation_id": null
}
```

If the brain doesn't know the answer (confidence below threshold), it still returns its best-effort answer but sets `"escalated": true` and creates a task for a human expert, returning `escalation_id`.

## `POST /escalations/{id}/resolve`

A human expert answers a question the brain couldn't. The answer is written back into the memory (as a new indexed document) so future questions on the same topic are answered directly.

Request:
```json
{ "answer": "Refunds over 90 days require manual approval from support@brilliantdirectories.com." }
```

Response: `{ "status": "resolved", "escalation_id": "..." }`

## `GET /escalations?status=open`

List open escalations (for a human-in-the-loop dashboard). Used by Task 2 to know when it must hand off instead of auto-replying.

## `GET /health`

`{ "status": "ok", "articles_indexed": 412, "last_refresh": "2026-12-10T03:00:00Z" }`

## `POST /refresh` (internal / cron-triggered, also callable manually)

Re-reads the sitemap, diffs against the last known state, and re-indexes only what changed (added/updated/removed). Returns a summary of the diff. Not required by Tasks 2/3 but documented for completeness.

---

### Error shape (all endpoints)

```json
{ "error": "message", "detail": "..." }
```

### Auth

None for the capstone (local-only, single trusted caller). Note this as a dropped feature in DESIGN.md.
