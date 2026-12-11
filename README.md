# AI Tech Consultant

One system that knows a software product inside out, answers its customer emails, and turns client meetings into scopes of work — built as three services that talk to each other over HTTP, not shared code.

```
task1-knowledge-brain/   Python/FastAPI  — scrapes a help center, answers questions, learns from humans
task2-inbox-agent/       TypeScript      — drafts email replies using Task 1, learns from edits
task3-meeting-to-scope/  Python          — turns meeting transcripts into a scope of work using Task 1
docs/                    shared API contract between the tasks
```

## Run it — one command

```bash
cp task1-knowledge-brain/.env.example task1-knowledge-brain/.env   # add your ANTHROPIC_API_KEY
cp task2-inbox-agent/.env.example task2-inbox-agent/.env           # add your ANTHROPIC_API_KEY
cp task3-meeting-to-scope/.env.example task3-meeting-to-scope/.env # add your ANTHROPIC_API_KEY

docker compose up --build
```

This starts Task 1 (`http://localhost:8000`) and Task 2 (`http://localhost:3000`). Task 1's index is empty until you run its one-time crawl (`docker compose exec knowledge-brain python -m scripts.initial_ingest`, or run it locally per Task 1's README — it can take a while the first time, so it isn't baked into container startup). Task 3 is a CLI job rather than a server, so it's invoked on demand instead of left running:

```bash
docker compose run --rm scope-agent run transcripts/meeting1_acme_freelancer_directory.md --client-name "Acme Freelancer Directory"
docker compose run --rm scope-agent approve "Acme Freelancer Directory"
```

### Running a task standalone (no Docker)

Each task also has its own README with local (non-Docker) run instructions and its own `.env.example`.

No API key was available in the environment this was built in, so none of the three could be run live end-to-end during development — see `DESIGN.md` for what that means for the write-up and `EVALS.md` for how to regenerate real numbers once you add a key. Task 2 is the exception: its full test suite (33 tests), `tsc --noEmit` type-check, and `npm install` were all run and pass in this build environment, since none of that needs a live key — only the actual Claude drafting calls do.

## Why this structure

Task 1 is the one piece of knowledge every other part depends on, so Tasks 2 and 3 call its API — they never import its code. That's the one architectural rule the brief requires, and it's also just correct: three teams could build Tasks 1-3 independently off `docs/task1-api-contract.md` without ever reading each other's source.

See `DESIGN.md` for the fuller write-up, `EVALS.md` for test cases and model comparisons, and `AI_LOG.md` for how this was built.
