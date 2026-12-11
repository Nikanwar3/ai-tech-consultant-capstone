# EVALS.md

## Honest status up front

The environment this project was built in has no `ANTHROPIC_API_KEY` and no network path to call Claude, so **no eval below has been run against a real model**. Every harness is real, runnable code — not a stub — and every question/test-case bank is real content, not placeholders. What's missing is the *output*. Before submitting, run:

```bash
cd task1-knowledge-brain && python -m scripts.initial_ingest && uvicorn app.main:app &
python -m evals.run_evals          # Task 1 quality/latency against the live API
python -m evals.compare_models     # Task 1 model comparison (20 questions x 3 models)

cd ../task3-meeting-to-scope
python -m evals.run_evals          # Task 3 settings-check accuracy
python -m evals.compare_models     # Task 3 model comparison on the same step

cd ../task2-inbox-agent
npm test                           # Task 2 classification + autonomy-streak logic (no API key needed)
```

and paste the real numbers into the tables below. Per the brief's own instruction, hiding this would cost more than showing it.

## Task 1 — Knowledge Brain

**25 test questions** in `task1-knowledge-brain/evals/questions.json`, covering: direct how-to questions answerable from the help center (billing, refunds, exports, security, templates), and questions expected to **not** be answerable from a generic help center because they describe custom/novel features (verified badges, read receipts, a native mobile app) — these exist specifically to test the escalation path, not just the happy path.

**Models compared**: Claude Haiku 4.5, Claude Sonnet 5, Claude Opus 5 — same 20 questions, same retrieved context, three separate calls each (`evals/compare_models.py`). Quality is measured by a keyword-match proxy (does the answer contain an expected term), which is a cheap automatic signal, not a substitute for a human reading the answers — a real submission should spot-check at least the disagreements between models by hand.

| Model | Avg latency | Total cost (20 q) | Keyword-hit rate |
|---|---|---|---|
| claude-haiku-4-5 | *(run the script)* | | |
| claude-sonnet-5 | | | |
| claude-opus-5 | | | |

**Reliability / safety checks built into the harness, not just quality:**
- `escalated` vs `expect_escalation` — does the system correctly know what it doesn't know?
- Empty-question input returns a 400 rather than a crash (`POST /ask` with `""`).
- A removed article (sitemap entry deleted) stops appearing in `/ask` sources — covered by `refresh.py`'s diff logic, not yet a scripted eval (see "what's missing" below).

**What's missing**: an eval that actually runs two consecutive `/refresh` calls against a sitemap fixture with one article removed, and asserts it stops appearing in answers. The crawler/refresh *logic* is implemented and unit-testable; the end-to-end eval of it is not yet written.

## Task 2 — Inbox Agent

**33 tests** across `tests/classify.test.ts`, `tests/autonomy.test.ts`, and `tests/learning.test.ts` — covering classification correctness across the 55 synthetic emails (`src/emails/sample_emails.json`), and the autonomy streak logic: a kind reaching 20 consecutive unedited approvals flips to auto-send, a single edit/rewrite/complaint resets that kind's streak to zero, and a kind can re-earn auto-send after a demotion. These are pure-logic tests with the Knowledge Brain HTTP call and the Anthropic call both mocked, so they run with no API key and no network.

**These have actually been run, in this environment** (unlike Tasks 1 and 3, this didn't require a live key):

```
✓ tests/classify.test.ts (13 tests)
✓ tests/learning.test.ts (7 tests)
✓ tests/autonomy.test.ts (13 tests)
Test Files  3 passed (3)
     Tests  33 passed (33)
```

`npx tsc -p tsconfig.json --noEmit` also passes with zero errors (strict mode + `noUnusedLocals`/`noUnusedParameters`/`noUncheckedIndexedAccess`). The full pipeline was also exercised live end-to-end with `npm run dev` + curl: classify → ground (against a non-running Task 1, correctly degrading to `grounding.unavailable`) → placeholder draft (no API key) → approve → autonomy counter update → JSONL write — all verified working.

**What's missing**: no model comparison for the drafting step itself, since that needs a real `ANTHROPIC_API_KEY` this environment doesn't have. The harness pattern from Task 1/3's `compare_models.py` (same N emails, N models, compare latency/cost/a human-graded voice-match score) would extend directly to `src/draft.ts` once a key is available — it hasn't been built yet because there was nothing to run it against here.

## Task 3 — Meeting to Scope of Work

**22 test cases** in `task3-meeting-to-scope/evals/cases.json` — one client ask each, labeled with the expected classification (`existing_setting` vs `custom_build`). This is the single highest-leverage eval in the whole project: getting this classification wrong either quotes a client custom-dev hours for a checkbox, or tells them something isn't possible when it already is. Cases span both directions and include near-miss pairs (e.g. "let members pause their listing" — existing setting — vs. "build a recommendation engine" — custom build) specifically to stress the boundary rather than only testing obvious cases.

**Models compared**: same three-model sweep (Haiku 4.5 / Sonnet 5 / Opus 5) on this classification step specifically, since it's the step called once per client ask and therefore the one where a cheaper model saves the most in aggregate (`evals/compare_models.py`).

| Model | Accuracy (22 cases) | Avg latency |
|---|---|---|
| claude-haiku-4-5 | *(run the script)* | |
| claude-sonnet-5 | | |
| claude-opus-5 | | |

**Human-in-the-loop and approval tests** (these *have* been run — they're pure Python with the LLM and HTTP calls mocked, see `tests/test_approval_gate.py`):
- A freshly-written proposal always has `approved: False` and a `PENDING_APPROVAL.txt` marker.
- `approve_proposal()` flips the flag, removes the marker, and snapshots the scope for the next follow-up's diff — verified by reading the files back after the call.
- Proposal markdown rendering says "do not send" when unapproved and "ready to send" when approved — a direct check against the brief's "nothing reaches the client until a human approves it."

**Reliability**: `knowledge_client.py`'s `ask_knowledge_brain()` returns a safe "unknown, escalate" response rather than raising if Task 1 is unreachable, so a settings-check failure degrades to "treat as custom work, ask a human" instead of crashing the whole pipeline — this is tested implicitly by `test_settings_checker.py`'s mock, but there's no explicit "Task 1 is down" eval case yet.

## Cost per task (template — fill in after running)

| Task | Unit | Est. cost/unit (from above) |
|---|---|---|
| Task 1 | per customer question answered | |
| Task 2 | per email drafted | |
| Task 3 | per client ask classified (x N asks per scope) | |

## What a full eval pass would still need

- Hand-verification of at least the cases where models disagree, not just the keyword-match proxy.
- The 10 to 30 hidden test questions/emails/transcripts the brief mentions testing against — none of that is visible from inside this build, so the eval banks above are this project's own best-effort stand-in, sized to roughly match the brief's "20+ per task" floor.
- A real end-to-end run: ingest the actual Brilliant Directories help center, run a real email batch through Task 2, and run a real role-played transcript through Task 3 — all of which require the missing API key.
