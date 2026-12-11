import json

import typer

from app.orchestrator import approve_proposal, run_pipeline

cli = typer.Typer(help="Meeting transcript -> scope of work -> estimate -> proposal.")


@cli.command()
def run(transcript: str, client_name: str = ""):
    """Run the full pipeline on a transcript file. Writes output/<client>/ with
    analysis.json, scope.json, estimates.json, proposal.md (and diff.json if
    this client has a previously approved scope on file)."""
    result = run_pipeline(transcript, client_name_hint=client_name)
    print(f"Wrote proposal for {result['client_name']} to {result['out_dir']}")
    print("Status: PENDING APPROVAL. Run `approve` before this goes to the client.")
    if result["diff"]:
        print("\nChanges since the last approved scope:")
        print(result["diff"].summary)


@cli.command()
def approve(client_name: str):
    """Human approval gate: marks a proposal as ready to send and snapshots
    its scope so the next follow-up meeting can be diffed against it."""
    proposal = approve_proposal(client_name)
    print(f"Approved proposal for {proposal.client_name}. It may now be sent to the client.")


@cli.command()
def show(client_name: str):
    """Print the current proposal.json for a client."""
    safe = client_name.strip().replace(" ", "_").lower()
    path = f"output/{safe}/proposal.json"
    print(json.dumps(json.loads(open(path).read()), indent=2))


if __name__ == "__main__":
    cli()
