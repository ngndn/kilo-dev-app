"""Celery task for aggregating sentiment scores into rankings."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.core.celery_app import celery_app
from app.core.database import SessionLocal
from app.models.sentiment import SentimentScore
from app.models.ranking import SentimentRanking
from app.models.ticker import Ticker
from app.models.sector import Sector

logger = logging.getLogger(__name__)

WINDOWS = {
    "1d": timedelta(days=1),
    "7d": timedelta(days=7),
    "30d": timedelta(days=30),
}


def _aggregate_entity(db, entity_type: str, entity_id: int, entity_label: str, window: str) -> None:
    """Compute and upsert a SentimentRanking for one entity/window combination."""
    delta = WINDOWS[window]
    since = datetime.now(tz=timezone.utc) - delta

    query = (
        db.query(
            func.avg(SentimentScore.score).label("avg_score"),
            func.count(SentimentScore.id).label("article_count"),
            func.sum(
                func.cast(SentimentScore.label == "bullish", db.bind.dialect.name == "postgresql" and "int" or "int")
            ).label("bullish_count"),
        )
        .filter(SentimentScore.scored_at >= since)
    )

    if entity_type == "ticker":
        query = query.filter(SentimentScore.ticker_id == entity_id)
    else:
        query = query.filter(SentimentScore.sector_id == entity_id)

    row = query.first()
    if not row or not row.article_count:
        return

    # Count label distributions
    scores = (
        db.query(SentimentScore.label)
        .filter(SentimentScore.scored_at >= since)
    )
    if entity_type == "ticker":
        scores = scores.filter(SentimentScore.ticker_id == entity_id)
    else:
        scores = scores.filter(SentimentScore.sector_id == entity_id)

    labels = [r.label for r in scores.all()]
    bullish_count = labels.count("bullish")
    bearish_count = labels.count("bearish")
    neutral_count = labels.count("neutral")

    # Compute previous window for momentum
    prev_since = since - delta
    prev_scores = (
        db.query(func.avg(SentimentScore.score).label("avg"))
        .filter(
            SentimentScore.scored_at >= prev_since,
            SentimentScore.scored_at < since,
        )
    )
    if entity_type == "ticker":
        prev_scores = prev_scores.filter(SentimentScore.ticker_id == entity_id)
    else:
        prev_scores = prev_scores.filter(SentimentScore.sector_id == entity_id)

    prev_row = prev_scores.first()
    momentum = None
    if prev_row and prev_row.avg is not None:
        momentum = float(row.avg_score) - float(prev_row.avg)

    ranking = SentimentRanking(
        entity_type=entity_type,
        entity_id=entity_id,
        entity_label=entity_label,
        window=window,
        avg_score=float(row.avg_score),
        article_count=int(row.article_count),
        bullish_count=bullish_count,
        bearish_count=bearish_count,
        neutral_count=neutral_count,
        momentum=momentum,
    )
    db.add(ranking)


@celery_app.task(name="app.tasks.aggregate.aggregate_all")
def aggregate_all():
    """Recompute all sentiment rankings for all windows."""
    db = SessionLocal()
    try:
        tickers = db.query(Ticker).all()
        sectors = db.query(Sector).all()
        count = 0
        for window in WINDOWS:
            for ticker in tickers:
                _aggregate_entity(db, "ticker", ticker.id, ticker.symbol, window)
                count += 1
            for sector in sectors:
                _aggregate_entity(db, "sector", sector.id, sector.name, window)
                count += 1
        db.commit()
        logger.info("Aggregated %d ranking entries across %d windows", count, len(WINDOWS))
        return {"rankings_computed": count}
    except Exception as exc:
        db.rollback()
        logger.error("Aggregation failed: %s", exc)
        raise
    finally:
        db.close()
