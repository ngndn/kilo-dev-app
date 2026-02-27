"""Scraper for CafeF (cafef.vn) - Vietnam's leading financial news portal."""
from __future__ import annotations

import logging
from datetime import datetime

import feedparser
from bs4 import BeautifulSoup

from app.scrapers.base import ArticleData, BaseScraper

logger = logging.getLogger(__name__)


class CafeFScraper(BaseScraper):
    source_name = "cafef"
    base_url = "https://cafef.vn"
    rss_urls = [
        "https://cafef.vn/rss/chung-khoan.rss",
        "https://cafef.vn/rss/tai-chinh.rss",
        "https://cafef.vn/rss/doanh-nghiep.rss",
        "https://cafef.vn/rss/bat-dong-san.rss",
    ]

    async def get_article_urls(self, limit: int = 50) -> list[str]:
        urls: list[str] = []
        per_feed = max(limit // len(self.rss_urls), 10)
        for rss_url in self.rss_urls:
            try:
                html = await self.fetch_html(rss_url)
                feed = feedparser.parse(html)
                for entry in feed.entries[:per_feed]:
                    link = entry.get("link", "")
                    if link and link not in urls:
                        urls.append(link)
            except Exception as exc:
                logger.warning("[cafef] RSS fetch error for %s: %s", rss_url, exc)
        return urls[:limit]

    async def parse_article(self, url: str, html: str) -> ArticleData:
        soup = BeautifulSoup(html, "lxml")

        title = ""
        h1 = soup.find("h1")
        if h1:
            title = h1.get_text(strip=True)

        # Summary / sapo
        summary = None
        sapo = soup.find("h2", class_="sapo") or soup.find("p", class_="sapo")
        if sapo:
            summary = sapo.get_text(strip=True)

        # Main content
        content_div = soup.find("div", class_="detail-content") or soup.find("div", id="mainContent")
        content = None
        if content_div:
            paragraphs = content_div.find_all("p")
            content = "\n".join(p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True))

        # Author
        author = None
        author_tag = soup.find("span", class_="author") or soup.find("a", class_="author")
        if author_tag:
            author = author_tag.get_text(strip=True)

        # Published date
        published_at = None
        time_tag = soup.find("span", class_="pdate") or soup.find("time")
        if time_tag:
            dt_str = time_tag.get("datetime") or time_tag.get_text(strip=True)
            try:
                published_at = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
            except Exception:
                pass

        return ArticleData(
            url=url,
            title=title or url,
            summary=summary,
            content=content,
            author=author,
            published_at=published_at,
            source=self.source_name,
        )
