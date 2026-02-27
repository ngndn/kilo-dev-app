from __future__ import annotations
from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict


class OrmBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Ticker ---
class TickerBase(OrmBase):
    symbol: str
    company_name: str
    exchange: str
    sector_id: int | None = None


class TickerOut(TickerBase):
    id: int
    created_at: datetime


# --- Sector ---
class SectorOut(OrmBase):
    id: int
    name: str
    name_vi: str


# --- News Article ---
class NewsArticleOut(OrmBase):
    id: int
    url: str
    title: str
    summary: str | None = None
    source: str
    author: str | None = None
    published_at: datetime | None = None
    fetched_at: datetime
    is_scored: bool


class NewsArticleDetail(NewsArticleOut):
    content: str | None = None
    sentiment_scores: list["SentimentScoreOut"] = []


# --- Sentiment Score ---
class SentimentScoreOut(OrmBase):
    id: int
    article_id: int
    ticker_id: int | None = None
    sector_id: int | None = None
    score: float
    confidence: float
    label: str
    reasoning: str | None = None
    tickers_mentioned: list[str] | None = None
    sectors_mentioned: list[str] | None = None
    llm_provider: str
    llm_model: str
    scored_at: datetime


# --- Ranking ---
class RankingOut(OrmBase):
    id: int
    entity_type: str
    entity_id: int
    entity_label: str
    window: str
    avg_score: float
    article_count: int
    bullish_count: int
    bearish_count: int
    neutral_count: int
    momentum: float | None = None
    computed_at: datetime


# --- Sentiment Trend Point ---
class TrendPoint(BaseModel):
    date: str   # ISO date string "YYYY-MM-DD"
    avg_score: float
    article_count: int


# --- Paginated response ---
class PaginatedResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[Any]


# Forward references
NewsArticleDetail.model_rebuild()
