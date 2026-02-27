"""API routes for tickers - detail page and trend data."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.ticker import Ticker
from app.models.news import NewsArticle
from app.models.sentiment import SentimentScore
from app.schemas.common import TickerOut, NewsArticleOut, SentimentScoreOut, TrendPoint, RankingOut

router = APIRouter(prefix="/tickers", tags=["tickers"])


@router.get("", response_model=list[TickerOut])
def list_tickers(db: Session = Depends(get_db)):
    """List all tickers."""
    return db.query(Ticker).order_by(Ticker.symbol).all()


@router.get("/{symbol}", response_model=TickerOut)
def get_ticker(symbol: str, db: Session = Depends(get_db)):
    ticker = db.query(Ticker).filter(Ticker.symbol == symbol.upper()).first()
    if not ticker:
        raise HTTPException(status_code=404, detail="Ticker not found")
    return ticker


@router.get("/{symbol}/news", response_model=list[NewsArticleOut])
def get_ticker_news(
    symbol: str,
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Return recent news articles that mention this ticker."""
    ticker = db.query(Ticker).filter(Ticker.symbol == symbol.upper()).first()
    if not ticker:
        raise HTTPException(status_code=404, detail="Ticker not found")

    article_ids = (
        db.query(SentimentScore.article_id)
        .filter(SentimentScore.ticker_id == ticker.id)
        .distinct()
        .subquery()
    )
    articles = (
        db.query(NewsArticle)
        .filter(NewsArticle.id.in_(article_ids))
        .order_by(NewsArticle.published_at.desc().nullslast())
        .limit(limit)
        .all()
    )
    return articles


@router.get("/{symbol}/trend", response_model=list[TrendPoint])
def get_ticker_trend(
    symbol: str,
    window: Literal["7d", "30d"] = Query("7d"),
    db: Session = Depends(get_db),
):
    """Return daily average sentiment trend for a ticker."""
    ticker = db.query(Ticker).filter(Ticker.symbol == symbol.upper()).first()
    if not ticker:
        raise HTTPException(status_code=404, detail="Ticker not found")

    days = 7 if window == "7d" else 30
    since = datetime.now(tz=timezone.utc) - timedelta(days=days)

    rows = (
        db.query(
            func.date(SentimentScore.scored_at).label("date"),
            func.avg(SentimentScore.score).label("avg_score"),
            func.count(SentimentScore.id).label("article_count"),
        )
        .filter(
            SentimentScore.ticker_id == ticker.id,
            SentimentScore.scored_at >= since,
        )
        .group_by(func.date(SentimentScore.scored_at))
        .order_by(func.date(SentimentScore.scored_at))
        .all()
    )

    return [
        TrendPoint(
            date=str(row.date),
            avg_score=round(float(row.avg_score), 4),
            article_count=int(row.article_count),
        )
        for row in rows
    ]


@router.get("/{symbol}/scores", response_model=list[SentimentScoreOut])
def get_ticker_scores(
    symbol: str,
    limit: int = Query(20),
    db: Session = Depends(get_db),
):
    ticker = db.query(Ticker).filter(Ticker.symbol == symbol.upper()).first()
    if not ticker:
        raise HTTPException(status_code=404, detail="Ticker not found")

    scores = (
        db.query(SentimentScore)
        .filter(SentimentScore.ticker_id == ticker.id)
        .order_by(SentimentScore.scored_at.desc())
        .limit(limit)
        .all()
    )
    return scores
