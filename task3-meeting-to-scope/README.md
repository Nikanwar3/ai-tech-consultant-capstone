# Task 3 — Meeting to Scope of Work

Six single-job agents turn a client meeting transcript into a scope of work,
an hour estimate, and a client-ready proposal — and diff a follow-up meeting
against the last approved scope.

## Pipeline

```
transcript
  -> TranscriptAnalyst   (extracts asks + clarifying questions; the only agent
                           that sees the raw transcript, so later agents never
                           deal with long raw text)
  -> SettingsChecker      (per ask, calls Task 1's /ask — is this already a
                           product setting, or genuinely custom work?)
  -> ScopeWriter           (asks + settings-check -> concrete scope items)
  -> Estimator             (scope items -> hour ranges + complexity)
  -> ProposalWriter        (scope + estimates -> client-ready proposal,
                           written with approved=False)
  -> [human approval gate] -- see `approve` command below
  -> DiffAgent             (only on a follow-up meeting: new scope vs. last
                           *approved* scope -> new / changed / removed /
                           out-of-scope-extra)
```

Nothing is ever sent to a client automatically. `run` always writes
`PENDING_APPROVAL.txt`; only the separate `approve` command clears it.

## Run it

```bash
pip install -r requirements.txt
cp .env.example .env   # add your ANTHROPIC_API_KEY; Task 1 should be running at KNOWLEDGE_BRAIN_URL

python -m app.main run transcripts/meeting1_acme_freelancer_directory.md --client-name "Acme Freelancer Directory"
# -> output/acme_freelancer_directory/{analysis,scope,estimates,proposal}.json, proposal.md, PENDING_APPROVAL.txt

python -m app.main approve "Acme Freelancer Directory"
# -> flips proposal.approved to True, snapshots the scope for the next follow-up's diff

python -m app.main run transcripts/meeting2_acme_freelancer_directory_followup.md --client-name "Acme Freelancer Directory"
# -> same as above, PLUS diff.json showing what changed since the approved scope
```

`transcripts/` includes three role-played meetings: an initial scoping call,
a follow-up for the same client where scope changes, and an unrelated second
client's kickoff call.

## Tests

```bash
pytest
```

Tests cover the approval gate, proposal rendering, and the settings-checker's
wiring — all without needing an API key or Task 1 running (the LLM and HTTP
calls are mocked). The agents themselves require `ANTHROPIC_API_KEY` to run
for real, since turning a transcript into a scope of work is the actual job
here, not something with a sensible non-LLM fallback.
