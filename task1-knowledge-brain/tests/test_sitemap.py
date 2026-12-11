import httpx
import pytest

from app.sitemap import fetch_sitemap, only_article_urls

SITEMAP_XML = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>https://support.brilliantdirectories.com/support/solutions/articles/123-how-to-x</loc>
    <lastmod>2026-01-01</lastmod>
  </url>
  <url>
    <loc>https://support.brilliantdirectories.com/support/solutions/456-folder-page</loc>
    <lastmod>2026-01-02</lastmod>
  </url>
</urlset>
"""


@pytest.mark.asyncio
async def test_fetch_and_filter_sitemap():
    def handler(request):
        return httpx.Response(200, text=SITEMAP_XML)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        entries = await fetch_sitemap("https://example.com/sitemap.xml", client)

    assert len(entries) == 2
    articles = only_article_urls(entries)
    assert len(articles) == 1
    assert "123-how-to-x" in articles[0].url
