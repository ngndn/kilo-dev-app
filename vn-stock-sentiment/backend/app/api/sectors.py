"""API routes for sectors."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.sector import Sector
from app.models.sentiment import SentimentScore
from app.schemas.common import SectorOut, TrendPoint

router = APIRouter(prefix="/sectors", tags=["sectors"])


@router.get("", response_model=list[SectorOut])
def list_sectors(db: Session = Depends(get_db)):
    return db.query(Sector).order_by(Sector.name).all()


@router.get("/{sector_id}/trend", response_model=list[TrendPoint])
def get_sector_trend(
    sector_id: int,
    window: Literal["7d", "30d"] = Query("7d"),
    db: Session = Depends(get_db),
):
    sector = db.query(Sector).filter(Sector.id == sector_id).first()
    if not sector:
        raise HTTPException(status_code=404, detail="Sector not found")

    days = 7 if window == "7d" else 30
    since = datetime.now(tz=timezone.utc) - timedelta(days=days)

    rows = (
        db.query(
            func.date(SentimentScore.scored_at).label("date"),
            func.avg(SentimentScore.score).label("avg_score"),
            func.count(SentimentScore.id).label("article_count"),
        )
        .filter(
            SentimentScore.sector_id == sector_id,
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
