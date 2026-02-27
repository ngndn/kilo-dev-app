"""Celery tasks for LLM sentiment scoring of unscored articles."""
from __future__ import annotations

import asyncio
import logging

from app.core.celery_app import celery_app
from app.core.database import SessionLocal
from app.core.llm import score_article
from app.models.news import NewsArticle
from app.models.sentiment import SentimentScore
from app.models.ticker import Ticker
from app.models.sector import Sector

logger = logging.getLogger(__name__)

BATCH_SIZE = 20  # articles per task invocation


async def _score_article(article: NewsArticle, db) -> int:
    """Score one article and persist per-ticker and per-sector scores. Returns count saved."""
    try:
        result = await score_article(
            title=article.title,
            summary=article.summary,
            content=article.content,
        )
    except Exception as exc:
        logger.error("LLM scoring failed for article %d: %s", article.id, exc)
        return 0

    saved = 0

    def _resolve_ticker(symbol: str) -> Ticker | None:
        return db.query(Ticker).filter(Ticker.symbol == symbol.upper()).first()

    def _resolve_sector(name: str) -> Sector | None:
        return (
            db.query(Sector)
            .filter(Sector.name.ilike(f"%{name}%"))
            .first()
        )

    # Persist one score per mentioned ticker
    for symbol in result.tickers_mentioned or []:
        ticker = _resolve_ticker(symbol)
        score = SentimentScore(
            article_id=article.id,
            ticker_id=ticker.id if ticker else None,
            sector_id=None,
            score=result.score,
            confidence=result.confidence,
            label=result.label,
            reasoning=result.reasoning,
            tickers_mentioned=result.tickers_mentioned,
            sectors_mentioned=result.sectors_mentioned,
            llm_provider=result.llm_provider,
            llm_model=result.llm_model,
        )
        db.add(score)
        saved += 1

    # Persist one score per mentioned sector
    for sector_name in result.sectors_mentioned or []:
        sector = _resolve_sector(sector_name)
        score = SentimentScore(
            article_id=article.id,
            ticker_id=None,
            sector_id=sector.id if sector else None,
            score=result.score,
            confidence=result.confidence,
            label=result.label,
            reasoning=result.reasoning,
            tickers_mentioned=result.tickers_mentioned,
            sectors_mentioned=result.sectors_mentioned,
            llm_provider=result.llm_provider,
            llm_model=result.llm_model,
        )
        db.add(score)
        saved += 1

    # If no tickers/sectors mentioned, save a general score
    if not result.tickers_mentioned and not result.sectors_mentioned:
        score = SentimentScore(
            article_id=article.id,
            ticker_id=None,
            sector_id=None,
            score=result.score,
            confidence=result.confidence,
            label=result.label,
            reasoning=result.reasoning,
            tickers_mentioned=[],
            sectors_mentioned=[],
            llm_provider=result.llm_provider,
            llm_model=result.llm_model,
        )
        db.add(score)
        saved += 1

    article.is_scored = True
    db.commit()
    return saved


async def _score_batch(article_ids: list[int]) -> dict:
    db = SessionLocal()
    total_scored = 0
    try:
        articles = db.query(NewsArticle).filter(NewsArticle.id.in_(article_ids)).all()
        for article in articles:
            saved = await _score_article(article, db)
            total_scored += saved
    finally:
        db.close()
    return {"scored_articles": len(article_ids), "scores_saved": total_scored}


@celery_app.task(name="app.tasks.score_sentiment.score_pending_articles", bind=True, max_retries=2)
def score_pending_articles(self, batch_size: int = BATCH_SIZE):
    """Pick up to batch_size unscored articles and score them."""
    db = SessionLocal()
    try:
        pending = (
            db.query(NewsArticle.id)
            .filter(NewsArticle.is_scored == False)  # noqa: E712
            .limit(batch_size)
            .all()
        )
        article_ids = [row.id for row in pending]
    finally:
        db.close()

    if not article_ids:
        logger.info("No pending articles to score.")
        return {"scored_articles": 0, "scores_saved": 0}

    logger.info("Scoring %d pending articles...", len(article_ids))
    try:
        result = asyncio.run(_score_batch(article_ids))
    except Exception as exc:
        logger.error("Score batch failed: %s", exc)
        raise self.retry(exc=exc, countdown=120)

    # If there are more unscored articles, chain another task
    if len(article_ids) == batch_size:
        score_pending_articles.apply_async(countdown=5)

    return result


@celery_app.task(name="app.tasks.score_sentiment.score_article_by_id")
def score_article_by_id(article_id: int):
    """Score a single article by its database ID. Useful for manual CLI invocation."""
    db = SessionLocal()
    try:
        article = db.query(NewsArticle).filter(NewsArticle.id == article_id).first()
        if not article:
            return {"error": f"Article {article_id} not found"}
        result = asyncio.run(_score_article(article, db))
        return {"article_id": article_id, "scores_saved": result}
    finally:
        db.close()
