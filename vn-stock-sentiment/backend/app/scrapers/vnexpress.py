"""Scraper for VnExpress Finance (vnexpress.net/kinh-doanh)."""
from __future__ import annotations

import logging
from datetime import datetime

import feedparser
from bs4 import BeautifulSoup

from app.scrapers.base import ArticleData, BaseScraper

logger = logging.getLogger(__name__)


class VnExpressScraper(BaseScraper):
    source_name = "vnexpress"
    base_url = "https://vnexpress.net"
    rss_urls = [
        "https://vnexpress.net/rss/kinh-doanh.rss",
        "https://vnexpress.net/rss/chung-khoan.rss",
        "https://vnexpress.net/rss/bat-dong-san.rss",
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
                logger.warning("[vnexpress] RSS fetch error for %s: %s", rss_url, exc)
        return urls[:limit]

    async def parse_article(self, url: str, html: str) -> ArticleData:
        soup = BeautifulSoup(html, "lxml")

        title = ""
        h1 = soup.find("h1", class_="title-detail")
        if not h1:
            h1 = soup.find("h1")
        if h1:
            title = h1.get_text(strip=True)

        summary = None
        desc = soup.find("p", class_="description")
        if desc:
            summary = desc.get_text(strip=True)

        content = None
        article_body = soup.find("article", class_="fck_detail")
        if article_body:
            paragraphs = article_body.find_all("p")
            content = "\n".join(p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True))

        author = None
        author_tag = soup.find("span", class_="author_mail") or soup.find("p", class_="author_mail")
        if author_tag:
            author = author_tag.get_text(strip=True)

        published_at = None
        time_tag = soup.find("span", class_="date")
        if time_tag:
            try:
                dt_str = time_tag.get_text(strip=True)
                # Format: "Thứ năm, 27/2/2025, 10:15 (GMT+7)"
                # We do best-effort parsing; fall back to None
                import re
                m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4}),\s*(\d{1,2}):(\d{2})", dt_str)
                if m:
                    day, month, year, hour, minute = map(int, m.groups())
                    published_at = datetime(year, month, day, hour, minute)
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
