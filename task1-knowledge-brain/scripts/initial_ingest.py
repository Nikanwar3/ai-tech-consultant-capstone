"""One-off full crawl of the help center. Run once before starting the API
(or let the API's daily scheduler pick it up the first night).

    python -m scripts.initial_ingest
"""
import asyncio

from app.refresh import run_refresh


async def main():
    summary = await run_refresh(full=True)
    print(f"Initial ingest done: {summary.added} added, {summary.updated} updated, "
          f"{summary.removed} removed, {summary.unchanged} unchanged.")


if __name__ == "__main__":
    asyncio.run(main())
