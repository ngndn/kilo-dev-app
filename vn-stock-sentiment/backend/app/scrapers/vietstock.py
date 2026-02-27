"""Scraper for Vietstock (vietstock.vn)."""
from __future__ import annotations

import logging
from datetime import datetime

import feedparser
from bs4 import BeautifulSoup

from app.scrapers.base import ArticleData, BaseScraper

logger = logging.getLogger(__name__)


class VietstockScraper(BaseScraper):
    source_name = "vietstock"
    base_url = "https://vietstock.vn"
    rss_urls = [
        "https://vietstock.vn/830/chung-khoan.rss",
        "https://vietstock.vn/132/tai-chinh-doanh-nghiep.rss",
        "https://vietstock.vn/829/bat-dong-san.rss",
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
                logger.warning("[vietstock] RSS fetch error for %s: %s", rss_url, exc)
        return urls[:limit]

    async def parse_article(self, url: str, html: str) -> ArticleData:
        soup = BeautifulSoup(html, "lxml")

        title = ""
        h1 = soup.find("h1", class_="article-title") or soup.find("h1")
        if h1:
            title = h1.get_text(strip=True)

        summary = None
        intro = soup.find("div", class_="article-intro") or soup.find("p", class_="article-intro")
        if intro:
            summary = intro.get_text(strip=True)

        content = None
        body = soup.find("div", class_="article-content") or soup.find("div", id="article-content")
        if body:
            paragraphs = body.find_all("p")
            content = "\n".join(p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True))

        author = None
        author_tag = soup.find("span", class_="author")
        if author_tag:
            author = author_tag.get_text(strip=True)

        published_at = None
        time_tag = soup.find("time") or soup.find("span", class_="date-time")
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
