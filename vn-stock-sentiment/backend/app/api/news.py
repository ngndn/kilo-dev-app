"""API routes for news articles."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.news import NewsArticle
from app.models.sentiment import SentimentScore
from app.schemas.common import NewsArticleOut, NewsArticleDetail, PaginatedResponse

router = APIRouter(prefix="/news", tags=["news"])


@router.get("", response_model=PaginatedResponse)
def list_news(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    source: str | None = Query(None),
    scored_only: bool = Query(False),
    db: Session = Depends(get_db),
):
    """Return a paginated list of news articles."""
    q = db.query(NewsArticle)
    if source:
        q = q.filter(NewsArticle.source == source)
    if scored_only:
        q = q.filter(NewsArticle.is_scored == True)  # noqa: E712

    total = q.count()
    items = (
        q.order_by(NewsArticle.fetched_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return PaginatedResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=[NewsArticleOut.model_validate(a) for a in items],
    )


@router.get("/{article_id}", response_model=NewsArticleDetail)
def get_article(article_id: int, db: Session = Depends(get_db)):
    """Return a single article with its sentiment scores."""
    article = db.query(NewsArticle).filter(NewsArticle.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")

    scores = (
        db.query(SentimentScore)
        .filter(SentimentScore.article_id == article_id)
        .all()
    )
    result = NewsArticleDetail.model_validate(article)
    from app.schemas.common import SentimentScoreOut
    result.sentiment_scores = [SentimentScoreOut.model_validate(s) for s in scores]
    return result
