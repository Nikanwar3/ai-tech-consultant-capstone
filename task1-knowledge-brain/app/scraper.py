"""Polite crawler for the help center.

Rate-limited (one request every `delay` seconds per worker, small worker pool),
and resumable: progress is written to a state file after every page so a crash
or Ctrl-C mid-crawl just resumes from where it left off on the next run.
"""
import asyncio
import json
import os
from dataclasses import dataclass, field
from pathlib import Path

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

from app.sitemap import SitemapEntry


@dataclass
class Article:
    url: str
    title: str
    text: str
    images: list[dict] = field(default_factory=list)  # [{"src": ..., "alt": ...}]
    lastmod: str | None = None


def load_state(state_file: str) -> dict:
    if not os.path.exists(state_file):
        return {"done_urls": {}}  # url -> lastmod seen
    with open(state_file) as f:
        return json.load(f)


def save_state(state_file: str, state: dict) -> None:
    Path(state_file).parent.mkdir(parents=True, exist_ok=True)
    tmp = state_file + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f)
    os.replace(tmp, state_file)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
async def fetch_article(url: str, client: httpx.AsyncClient) -> str:
    resp = await client.get(url, timeout=30.0)
    resp.raise_for_status()
    return resp.text


def parse_article(url: str, html: str, lastmod: str | None) -> Article:
    soup = BeautifulSoup(html, "lxml")
    title_tag = soup.find("h1") or soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else url

    body = soup.find("article") or soup.find("div", class_="article-body") or soup.find("main") or soup
    text = body.get_text("\n", strip=True)

    images = []
    for img in body.find_all("img"):
        src = img.get("src")
        if not src:
            continue
        images.append({"src": src, "alt": img.get("alt", "")})

    return Article(url=url, title=title, text=text, images=images, lastmod=lastmod)


async def crawl(
    entries: list[SitemapEntry],
    state_file: str,
    concurrency: int = 2,
    delay_seconds: float = 1.0,
    only_changed: bool = True,
) -> list[Article]:
    """Crawl the given sitemap entries politely, resuming from state_file.

    If `only_changed` is True, skips URLs whose lastmod hasn't changed since
    the last successful crawl (used for the daily refresh).
    """
    state = load_state(state_file)
    done = state.get("done_urls", {})

    todo = [
        e for e in entries
        if not (only_changed and done.get(e.url) == e.lastmod)
    ]

    articles: list[Article] = []
    sem = asyncio.Semaphore(concurrency)

    async with httpx.AsyncClient(headers={"User-Agent": "AI-Tech-Consultant-Bot/1.0 (+research)"}) as client:
        async def worker(entry: SitemapEntry):
            async with sem:
                html = await fetch_article(entry.url, client)
                article = parse_article(entry.url, html, entry.lastmod)
                articles.append(article)
                done[entry.url] = entry.lastmod
                save_state(state_file, {"done_urls": done})
                await asyncio.sleep(delay_seconds)

        # Run with bounded concurrency; state is saved incrementally so a
        # crash mid-crawl only loses the (small) in-flight batch.
        for i in range(0, len(todo), concurrency):
            batch = todo[i : i + concurrency]
            await asyncio.gather(*(worker(e) for e in batch))

    return articles
