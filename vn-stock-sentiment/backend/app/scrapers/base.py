from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import AsyncIterator

import httpx

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0 Safari/537.36"
    ),
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


@dataclass
class ArticleData:
    url: str
    title: str
    source: str
    summary: str | None = None
    content: str | None = None
    author: str | None = None
    published_at: datetime | None = None
    language: str = "vi"
    extra: dict = field(default_factory=dict)


class BaseScraper(ABC):
    """Abstract base class for all Vietnamese financial news scrapers."""

    source_name: str = "unknown"
    rss_urls: list[str] = []
    base_url: str = ""

    def __init__(self, timeout: int = 20, max_retries: int = 3):
        self.timeout = timeout
        self.max_retries = max_retries
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> "BaseScraper":
        self._client = httpx.AsyncClient(
            headers=HEADERS,
            timeout=self.timeout,
            follow_redirects=True,
        )
        return self

    async def __aexit__(self, *args: object) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None:
            raise RuntimeError("Scraper must be used as async context manager")
        return self._client

    async def fetch_html(self, url: str) -> str:
        """Fetch raw HTML from a URL with retry logic."""
        for attempt in range(1, self.max_retries + 1):
            try:
                resp = await self.client.get(url)
                resp.raise_for_status()
                return resp.text
            except httpx.HTTPStatusError as exc:
                logger.warning("HTTP %s for %s (attempt %d/%d)", exc.response.status_code, url, attempt, self.max_retries)
            except httpx.RequestError as exc:
                logger.warning("Request error for %s: %s (attempt %d/%d)", url, exc, attempt, self.max_retries)
            if attempt == self.max_retries:
                raise RuntimeError(f"Failed to fetch {url} after {self.max_retries} attempts")
        return ""

    @abstractmethod
    async def get_article_urls(self, limit: int = 50) -> list[str]:
        """Return a list of article URLs to scrape from this source."""

    @abstractmethod
    async def parse_article(self, url: str, html: str) -> ArticleData:
        """Parse an article page and return structured data."""

    async def scrape(self, limit: int = 50) -> AsyncIterator[ArticleData]:
        """Main entry point: yields ArticleData for each article."""
        urls = await self.get_article_urls(limit=limit)
        logger.info("[%s] Found %d article URLs", self.source_name, len(urls))
        for url in urls:
            try:
                html = await self.fetch_html(url)
                article = await self.parse_article(url, html)
                yield article
            except Exception as exc:
                logger.error("[%s] Failed to scrape %s: %s", self.source_name, url, exc)
                continue
