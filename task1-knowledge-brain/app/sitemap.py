"""Fetch and parse the help center sitemap into (url, lastmod) pairs."""
import httpx
from bs4 import BeautifulSoup
from dataclasses import dataclass


@dataclass
class SitemapEntry:
    url: str
    lastmod: str | None


async def fetch_sitemap(sitemap_url: str, client: httpx.AsyncClient) -> list[SitemapEntry]:
    resp = await client.get(sitemap_url, timeout=30.0)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml-xml")

    entries = []
    for loc in soup.find_all("url"):
        url_tag = loc.find("loc")
        if not url_tag:
            continue
        lastmod_tag = loc.find("lastmod")
        entries.append(
            SitemapEntry(
                url=url_tag.text.strip(),
                lastmod=lastmod_tag.text.strip() if lastmod_tag else None,
            )
        )

    # Help-center sitemaps are sometimes a sitemap-index pointing at child sitemaps.
    for sitemap_tag in soup.find_all("sitemap"):
        loc = sitemap_tag.find("loc")
        if loc:
            child = await fetch_sitemap(loc.text.strip(), client)
            entries.extend(child)

    return entries


def only_article_urls(entries: list[SitemapEntry]) -> list[SitemapEntry]:
    """The sitemap includes category/folder index pages too; we only want articles."""
    return [e for e in entries if "/solutions/articles/" in e.url]
