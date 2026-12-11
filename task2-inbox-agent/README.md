# Inbox Agent (Task 2)

An agent that reads customer emails, drafts replies grounded in the Knowledge Brain's
HTTP API (Task 1), and learns from human edits until it can safely auto-send some kinds
of email without review.

## What it does

1. **Classify** — each incoming email is classified into one of seven kinds using a
   pure, deterministic keyword matcher (`src/classify.ts`): `how_to`, `new_project`,
   `refund_request`, `complaint`, `quote_request`, `follow_up`, `spam_other`.
2. **Ground** — the email's subject + body is sent to Task 1's Knowledge Brain
   (`POST /ask`) to get an answer grounded in the help center, plus confidence and
   sources.
3. **Draft** — a reply is drafted in the company voice (see below) using the Anthropic
   TypeScript SDK, including a few recent human-approved replies of the same kind as
   few-shot examples. If `ANTHROPIC_API_KEY` is not set, a clearly-labeled placeholder
   draft is returned instead of crashing.
4. **Learn** — every human outcome (approve / edit / write-your-own) is persisted so the
   system can improve and so autonomy decisions are auditable.
5. **Autonomize** — once a kind has 20 consecutive un-edited sends, it's promoted to
   auto-send; any edit, rewrite, or flagged complaint demotes it back to human review
   immediately. See the rule comment at the top of `src/autonomy.ts`.

### Company voice

Friendly and plain-English, like a helpful colleague — not a corporate script. Short
paragraphs, no jargon, no over-apologizing, acknowledge what the customer asked before
answering, and always sign off `— The Support Team`. Documented as `VOICE_GUIDE` at the
top of `src/draft.ts`.

## Running it

```bash
npm install
cp .env.example .env   # fill in ANTHROPIC_API_KEY if you have one; works fine without it
npm run dev
```

Then open http://localhost:3000 — a single static page with an inbox list, a draft
preview with Approve / Edit-and-send / Write-own-reply buttons, and a live per-kind
autonomy panel (streak, auto-send on/off, totals).

`npm run build` compiles to `dist/` with `tsc`; `npm test` runs the Vitest suite.

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `ANTHROPIC_API_KEY` | _(unset)_ | If unset, drafting returns a labeled placeholder instead of calling Claude. |
| `ANTHROPIC_MODEL` | `claude-opus-5` | Model used for drafting. |
| `KNOWLEDGE_BRAIN_URL` | `http://localhost:8000` | Base URL of Task 1's FastAPI service. |
| `PORT` | `3000` | Port this server listens on. |

## API

All endpoints are served by `src/server.ts` (plain `node:http`, no framework) and
consumed by `public/index.html`.

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/emails` | List all emails with id, from, subject, receivedAt, kind, status. |
| `GET` | `/api/emails/:id/draft` | Classify + ground + draft the email (cached after first call), returning full detail. Auto-sends immediately if the kind's auto-send is enabled. |
| `POST` | `/api/emails/:id/respond` | Body `{ action: "approve" \| "edit" \| "rewrite" \| "flag_complaint", text?: string }`. `text` is required for `edit` and `rewrite`. Records the outcome, updates autonomy, returns the updated email detail. |
| `GET` | `/api/autonomy` | Per-kind streak, auto-send on/off, and outcome totals. |

Error shape on failure: `{ "error": "message", "detail"?: "..." }`.

## What's mocked vs. what needs a real key

- **Knowledge Brain calls** (`src/knowledgeBrain.ts`) are real `fetch` calls to Task 1.
  If Task 1 isn't running, the call fails gracefully (`grounding.unavailable: true`) —
  the pipeline still works, it just can't ground the draft in real help-center content.
- **Anthropic calls** (`src/draft.ts`) need a real `ANTHROPIC_API_KEY` to actually call
  Claude. There is **no API key available in this build environment**, so this was never
  live-tested against the real API — only the placeholder path. The code follows the
  documented SDK usage (`new Anthropic({apiKey})`, `client.messages.create(...)`) and
  fails gracefully (catches every error) if the key is missing, invalid, or the request
  fails for any reason.
- **Tests** (`tests/*.test.ts`) never hit the network or require a key — they test
  `classify.ts`, `autonomy.ts`, and `learning.ts` directly as pure functions / file I/O
  against temp directories.

## Human-in-the-loop learning — what each outcome teaches the system

| Outcome | Stored as | What it's used for |
|---|---|---|
| Approved as-is | `data/accepted_examples.jsonl` | Few-shot example of good tone for that kind, fed back into future drafting prompts. |
| Edited before send | `data/edits.jsonl` | An (original, edited) pair — the raw material for "what to fix," kept for inspection/future tuning. |
| Written from scratch | `data/rewrites.jsonl` | The heaviest signal: the draft was unusable, meaning classification or the whole approach was likely wrong for this kind of email. |

`data/` is gitignored (only `.gitkeep` is tracked) since it's runtime-generated state.

## Autonomy promotion/demotion rule

See the comment at the top of `src/autonomy.ts` for the authoritative rule. Summary:

- **Promotion:** 20 consecutive approvals (no edits) of the same kind → that kind's
  `autoSendEnabled` flips to `true` and future drafts of that kind are sent without
  waiting for a human.
- **Demotion:** an edit, a from-scratch rewrite, or a flagged complaint about an
  already-sent email of that kind → streak resets to 0 and `autoSendEnabled` flips back
  to `false` immediately, regardless of how long the streak was.

State lives in `data/autonomy.json` as a plain, human-readable JSON object — open it to
see exactly why a kind is or isn't currently trusted to auto-send.

## Synthetic email data

`src/emails/sample_emails.json` has 55 hand-written emails covering all seven kinds,
including multi-part questions, non-native-English phrasing, angry/caps-lock
complaints, and spam. Several are grounded in a Brilliant-Directories-style membership
website SaaS (billing, member directories, design templates, refunds, cancellations) so
they plausibly connect to Task 1's knowledge base.
