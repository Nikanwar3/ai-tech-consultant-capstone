"""Daily refresh job: diff the sitemap against last-known state, crawl only
what's new/changed, caption any new images, re-chunk, and re-index. Pages
removed from the sitemap are deleted from the vector store so stale answers
can't surface."""
import asyncio
from datetime import datetime, timezone

import httpx

from app.chunker import chunk_article
from app.config import settings
from app.images import caption_image
from app.models import RefreshSummary
from app.scraper import Article, crawl, load_state, save_state
from app.sitemap import fetch_sitemap, only_article_urls
from app.vectorstore import delete_article, upsert_article_chunks

_last_refresh: str | None = None


def last_refresh_at() -> str | None:
    return _last_refresh


async def _index_article(article: Article) -> None:
    captions = [
        await caption_image(img["src"], img["alt"], article.title)
        for img in article.images
    ]
    chunks = chunk_article(article.url, article.title, article.text, captions)
    upsert_article_chunks(article.url, article.title, chunks)


async def run_refresh(full: bool = False) -> RefreshSummary:
    global _last_refresh

    async with httpx.AsyncClient() as client:
        entries = only_article_urls(await fetch_sitemap(settings.sitemap_url, client))

    state = load_state(settings.state_file)
    previously_known = set(state.get("done_urls", {}).keys())
    current_urls = {e.url for e in entries}

    removed = previously_known - current_urls
    for url in removed:
        delete_article(url)
    if removed:
        remaining = {u: lm for u, lm in state.get("done_urls", {}).items() if u not in removed}
        save_state(settings.state_file, {"done_urls": remaining})

    added = sum(1 for e in entries if e.url not in previously_known)
    updated_candidates = {
        e.url for e in entries
        if e.url in previously_known and state["done_urls"].get(e.url) != e.lastmod
    }

    articles = await crawl(
        entries,
        settings.state_file,
        concurrency=settings.crawl_concurrency,
        delay_seconds=settings.crawl_delay_seconds,
        only_changed=not full,
    )

    for article in articles:
        await _index_article(article)

    _last_refresh = datetime.now(timezone.utc).isoformat()

    updated = sum(1 for a in articles if a.url in updated_candidates)
    unchanged = len(current_urls) - added - updated

    return RefreshSummary(
        added=added,
        updated=updated,
        removed=len(removed),
        unchanged=max(0, unchanged),
        ran_at=_last_refresh,
    )


def start_scheduler():
    """Runs run_refresh() once a day. Imported lazily so tests don't need apscheduler running."""
    from apscheduler.schedulers.asyncio import AsyncIOScheduler

    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        lambda: asyncio.create_task(run_refresh(full=False)),
        "cron",
        hour=settings.refresh_cron_hour,
    )
    scheduler.start()
    return scheduler
