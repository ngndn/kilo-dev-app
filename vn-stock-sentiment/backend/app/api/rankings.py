"""API routes for sentiment rankings (leaderboard and heatmap)."""
from __future__ import annotations

from typing import Literal
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.ranking import SentimentRanking
from app.schemas.common import RankingOut

router = APIRouter(prefix="/rankings", tags=["rankings"])


@router.get("/leaderboard", response_model=list[RankingOut])
def get_leaderboard(
    window: Literal["1d", "7d", "30d"] = Query("1d"),
    entity_type: Literal["ticker", "sector"] = Query("ticker"),
    top: int = Query(20, ge=1, le=100),
    order: Literal["bullish", "bearish"] = Query("bullish"),
    db: Session = Depends(get_db),
):
    """
    Return top-N entities ranked by sentiment score.
    - order=bullish  → sorted descending (most positive first)
    - order=bearish  → sorted ascending (most negative first)
    """
    q = (
        db.query(SentimentRanking)
        .filter(
            SentimentRanking.entity_type == entity_type,
            SentimentRanking.window == window,
        )
        # Pick the latest computed_at per entity
        .order_by(SentimentRanking.entity_id, SentimentRanking.computed_at.desc())
        .distinct(SentimentRanking.entity_id)
    )

    rows = q.all()

    # Sort in Python after deduplication
    reverse = order == "bullish"
    rows.sort(key=lambda r: r.avg_score, reverse=reverse)
    return rows[:top]


@router.get("/heatmap", response_model=list[RankingOut])
def get_sector_heatmap(
    window: Literal["1d", "7d", "30d"] = Query("7d"),
    db: Session = Depends(get_db),
):
    """Return the latest sector-level sentiment scores for a heatmap view."""
    subq = (
        db.query(
            SentimentRanking.entity_id,
            SentimentRanking.computed_at,
        )
        .filter(SentimentRanking.entity_type == "sector", SentimentRanking.window == window)
        .order_by(SentimentRanking.entity_id, SentimentRanking.computed_at.desc())
        .distinct(SentimentRanking.entity_id)
        .subquery()
    )

    rows = (
        db.query(SentimentRanking)
        .join(
            subq,
            (SentimentRanking.entity_id == subq.c.entity_id)
            & (SentimentRanking.computed_at == subq.c.computed_at),
        )
        .filter(SentimentRanking.entity_type == "sector", SentimentRanking.window == window)
        .all()
    )
    return rows
