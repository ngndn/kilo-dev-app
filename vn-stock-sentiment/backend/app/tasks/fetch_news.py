"""Celery tasks for fetching news from all scrapers."""
from __future__ import annotations

import asyncio
import logging

from sqlalchemy.exc import IntegrityError

from app.core.celery_app import celery_app
from app.core.database import SessionLocal
from app.models.news import NewsArticle
from app.scrapers import ALL_SCRAPERS

logger = logging.getLogger(__name__)


async def _fetch_source(scraper_cls, limit: int) -> int:
    """Run a single scraper and persist new articles. Returns count of new articles."""
    db = SessionLocal()
    new_count = 0
    try:
        async with scraper_cls() as scraper:
            async for article_data in scraper.scrape(limit=limit):
                # Check for duplicate URL
                existing = db.query(NewsArticle).filter(NewsArticle.url == article_data.url).first()
                if existing:
                    continue
                article = NewsArticle(
                    url=article_data.url,
                    title=article_data.title,
                    summary=article_data.summary,
                    content=article_data.content,
                    source=article_data.source,
                    author=article_data.author,
                    published_at=article_data.published_at,
                    language=article_data.language,
                    is_scored=False,
                )
                db.add(article)
                try:
                    db.commit()
                    new_count += 1
                except IntegrityError:
                    db.rollback()
    except Exception as exc:
        logger.error("[%s] Scrape failed: %s", scraper_cls.source_name, exc)
    finally:
        db.close()
    return new_count


@celery_app.task(name="app.tasks.fetch_news.fetch_source", bind=True, max_retries=2)
def fetch_source(self, scraper_name: str, limit: int = 50):
    """Fetch news from a single source by name."""
    from app.scrapers import ALL_SCRAPERS
    scraper_cls = next((s for s in ALL_SCRAPERS if s.source_name == scraper_name), None)
    if not scraper_cls:
        logger.warning("Unknown scraper: %s", scraper_name)
        return {"source": scraper_name, "new_articles": 0, "error": "unknown scraper"}
    try:
        new_count = asyncio.run(_fetch_source(scraper_cls, limit))
        logger.info("[%s] Fetched %d new articles", scraper_name, new_count)
        # Trigger scoring of unscored articles
        from app.tasks.score_sentiment import score_pending_articles
        score_pending_articles.delay()
        return {"source": scraper_name, "new_articles": new_count}
    except Exception as exc:
        logger.error("[%s] Task error: %s", scraper_name, exc)
        raise self.retry(exc=exc, countdown=60)


@celery_app.task(name="app.tasks.fetch_news.fetch_all_sources")
def fetch_all_sources(limit_per_source: int = 50):
    """Fetch news from all sources in parallel (as separate subtasks)."""
    from app.scrapers import ALL_SCRAPERS
    results = []
    for scraper_cls in ALL_SCRAPERS:
        result = fetch_source.delay(scraper_cls.source_name, limit_per_source)
        results.append(result.id)
    logger.info("Dispatched fetch tasks for %d sources", len(ALL_SCRAPERS))
    return {"dispatched": len(ALL_SCRAPERS), "task_ids": results}
