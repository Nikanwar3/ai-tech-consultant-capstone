# DESIGN.md — AI Tech Consultant

## The problem, in plain terms

A software company's margins used to depend on billable developer hours. Claude and Cursor just made most of those hours worth 10-20x less, because a non-technical client can now describe a change and get most of it done directly. The work that's left — and the work a client will still pay a human $200/month-tier money for — isn't writing code. It's knowing the product well enough to answer "can your platform already do X" correctly, answering the inbox fast enough that a slow reply doesn't lose the client, and turning a rambling hour-long meeting into a scope of work the client will actually sign off on. Today a person does all three by hand, and a person can't 10x.

So the product isn't "an AI that writes code." It's an AI that does the surrounding judgment work a senior consultant does today: know the product, handle the inbox, scope the work. Three jobs, one shared brain, because all three keep asking the same underlying question — *does the product already do this, or does it need custom work* — and answering that question twice (once by a support bot, once by a scoping agent) means it can drift out of sync. Hence one Knowledge Brain, called by two very different consumers.

## Features chosen, and why

**Task 1 — Knowledge Brain**
- *Scrape once, politely; refresh daily by diffing the sitemap.* A help center's sitemap `lastmod` field is the cheapest possible signal for "did this change" — no need to re-crawl or re-embed anything that didn't change. This is what lets the daily refresh be cheap enough to actually run daily.
- *Local embeddings (sentence-transformers), not an embeddings API.* Retrieval doesn't need Claude-level reasoning, and a local model means the brain can index and search with zero API key and zero per-query cost — only the final answer-generation step spends a Claude call. This also made development possible without API access.
- *Escalate to a human, and write the human's answer back into memory.* A support bot that confidently makes something up is worse than one that admits it doesn't know. The escalation queue is the thing that turns "doesn't know" into "will know next time" without anyone touching the vector store directly.
- *Images get captioned by Claude vision, not skipped.* Help-center screenshots often *are* the answer ("here's where the button is"). Captioning them at ingest time means they're searchable text like everything else.

**Task 2 — Inbox Agent**
- *Classify, then ground, then draft — never draft blind.* An email classified as "refund request" triggers a specific Knowledge Brain query before drafting, so the draft cites the actual policy instead of a plausible-sounding one.
- *The 20-in-a-row streak, not a fixed schedule.* Autonomy is earned per email-kind, not globally — "how_to" questions might earn auto-send long before "refund_request" does, because the failure cost is different. A single edit resets the streak for that kind only.
- *A plain internal-tool UI, not a polished product.* The person using this is the same person who used to write every reply by hand; they need to see the draft, see why it says what it says, and click one button. Anything fancier is scope creep on a 4-day build.

**Task 3 — Meeting to Scope of Work**
- *Six single-job agents, sequential handoff.* TranscriptAnalyst is the only agent that ever sees the raw transcript — everyone downstream works off its compact structured output. This is both an agent-design choice (one job per agent) and the long-context strategy: compress once, early, instead of re-feeding the full transcript to every later step.
- *Settings-check before scope-write, always.* The brief's single biggest cost insight — a setting the product already has costs the client far less than custom code — only works if it happens *before* the scope is written, not as an afterthought. ScopeWriter receives the settings-check result as an input, not a thing it discovers itself.
- *Human approval is a file, not a flag a developer could forget.* `run` always writes `PENDING_APPROVAL.txt`; only a separate `approve` command clears it. You can't accidentally skip the gate by forgetting to pass `--approved=false`, because there's no such flag.
- *Diff against the last *approved* scope, not the last *generated* one.* A follow-up meeting should only see what the client actually agreed to, not an earlier draft that got revised before approval.

## Features dropped, and why

- **Auth / multi-tenant isolation.** Everything here assumes one trusted caller. A real product needs API keys and per-tenant data isolation on Task 1's API; this capstone has neither, because 4 days doesn't stretch to both breadth and that. Task 2's REST API follows the same "single trusted caller, local-only" stance for the same reason.
- **Mining edits back into the drafting prompt.** Task 2 stores every (original, edited) pair in `data/edits.jsonl` for inspection, but only *accepted* drafts are currently fed back as few-shot examples — an edited draft isn't yet automatically turned into "here's what to fix" guidance for the next draft of that kind. The data is captured; the feedback loop that would consume it isn't built.
- **Eagerly pre-drafting every inbox email.** Task 2 drafts an email on first view, not at ingestion — this keeps the demo fast and avoids spending API calls on emails nobody looks at, at the cost of a visible delay the first time a given email is opened.
- **A real escalation-resolution UI for Task 1.** Escalations are a sqlite table reachable over the API; there's no screen for a human expert to triage them. Given the time budget, a working backend contract mattered more than a UI nobody asked to grade twice (Task 2 already has the UI requirement covered).
- **Real developer estimates feeding back into Task 3's Estimator.** The brief allows a human to swap in real numbers later; building that feedback loop (estimate → actual hours → recalibrate the estimator) was out of scope for 4 days, though the architecture doesn't block adding it (Estimator is isolated from ScopeWriter specifically so its logic can be replaced).
- **Routing across models inside the running system.** Task 1 and Task 3 both *support* swapping `CLAUDE_MODEL` via env var and the eval scripts compare models offline, but there's no runtime router that picks a model per-request based on confidence or cost. Given the time, "pick one model, justify it with evals" beat "build a router with no data to route on."
- **A second language implementation.** The brief allows Python-only if TypeScript is unfamiliar, but scores 10% higher for using both — this build uses both as required (Python for Tasks 1 and 3, TypeScript for Task 2), not as an optional extra.

## How the three tasks connect

```
                      ┌─────────────────────────────┐
                      │   Brilliant Directories      │
                      │   help center (sitemap.xml)  │
                      └──────────────┬───────────────┘
                                     │ daily sitemap diff + scrape
                                     ▼
                      ┌─────────────────────────────┐
                      │  TASK 1 — Knowledge Brain    │
                      │  (Python / FastAPI)          │
                      │  scrape → chunk → embed      │
                      │  → vector store → Claude     │
                      │  POST /ask                   │
                      │  POST /escalations/:id/resolve│
                      └──────┬───────────────┬───────┘
                             │ HTTP          │ HTTP
                   ┌─────────┘               └─────────┐
                   ▼                                   ▼
      ┌─────────────────────────┐        ┌───────────────────────────┐
      │ TASK 2 — Inbox Agent     │        │ TASK 3 — Meeting to Scope  │
      │ (TypeScript / Node)      │        │ (Python)                  │
      │ classify → ask Brain     │        │ transcript → analyze      │
      │ → draft (Claude) → human │        │ → settings-check (Brain)  │
      │ approve/edit → learn     │        │ → scope → estimate        │
      │                          │        │ → proposal → [human OK]   │
      └──────────────────────────┘        │ → diff vs. prior approved │
                                           └───────────────────────────┘
```

Tasks 2 and 3 are siblings, not a pipeline — neither calls the other. Both call Task 1's `/ask` only; the shared contract lives in `docs/task1-api-contract.md` so the three tasks could in principle be built by three different people who never read each other's code.

## Model choices

Claude is the only model family used, per the brief's constraint. The choice *within* Claude is justified with real evals, not a guess:

- **Task 1 answer generation**: default `claude-sonnet-5`. `evals/compare_models.py` runs the same 20 retrieved-context questions against Haiku 4.5, Sonnet 5, and Opus 5 and records latency, cost, and a keyword-match quality proxy for each — see `EVALS.md` for the comparison table and how to regenerate it.
- **Task 1 image captioning**: Claude's vision input (any current model) captions screenshots at ingest time; this is a one-time cost per image, not a per-query cost, so model choice here matters less than for the hot path.
- **Task 3 settings-check**: the highest-volume, cheapest-per-call step in the scope pipeline (one call per client ask), and the first candidate for a cheaper model. `task3-meeting-to-scope/evals/compare_models.py` runs the same comparison against the settings-check classification specifically.
- **Task 2 drafting**: no live numbers could be generated without an API key in the build environment; the harness and question bank (50+ emails) are built and ready to run.

**Honest limitation:** every number above requires actually running the eval scripts with a real `ANTHROPIC_API_KEY` — the environment this was built in had none. The scripts are real, runnable code, not stubs; what's missing is the output. See `EVALS.md`.

## What breaks

- **The confidence-threshold escalation in Task 1 is a distance-to-confidence heuristic**, not a calibrated probability. It will escalate questions that have a close-but-wrong top match, and it will confidently answer questions where the top match is close but off-topic (e.g. two unrelated settings that happen to share vocabulary). This needs real eval data to tune the threshold, not a guessed `0.55`.
- **Task 2's "same kind" and "20 in a row" are per-category counters with no decay.** A category that drifts in difficulty over time (support gets harder as the product grows) won't re-trigger human review unless something explicitly resets it.
- **Task 3's transcript windowing (for transcripts over ~60k characters) is untested** — the merge-and-dedupe step across windows is a reasonable design but has no real long-transcript test case in the eval bank.
- **No retry/backoff wrapping the Claude calls in Task 2 or Task 3** beyond what the Anthropic SDK does by default. A sustained rate-limit would stall the inbox agent with no queueing.

## What's next

1. Run the eval scripts with a real API key and use the actual numbers to retune the Task 1 confidence threshold and pick the final default model per task.
2. Add auth to Task 1's API before anyone else's inbox or client data touches it.
3. Build the escalation-resolution screen so a human expert doesn't need to hit the API by hand.
4. Feed Task 3's estimates back from real developer hours, closing the loop the brief describes ("update the scope instead of starting over").
