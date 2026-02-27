from datetime import datetime
from sqlalchemy import String, DateTime, func, Text, Float, Integer, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class SentimentScore(Base):
    """
    LLM-generated sentiment score for a news article in relation to a specific ticker.

    score: float in [-1.0, 1.0]
        -1.0 = strongly bearish
         0.0 = neutral
        +1.0 = strongly bullish

    confidence: float in [0.0, 1.0]
    """

    __tablename__ = "sentiment_scores"

    id: Mapped[int] = mapped_column(primary_key=True)

    article_id: Mapped[int] = mapped_column(
        ForeignKey("news_articles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ticker_id: Mapped[int | None] = mapped_column(
        ForeignKey("tickers.id", ondelete="CASCADE"), nullable=True, index=True
    )
    sector_id: Mapped[int | None] = mapped_column(
        ForeignKey("sectors.id", ondelete="CASCADE"), nullable=True, index=True
    )

    score: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    label: Mapped[str] = mapped_column(String(20), nullable=False)  # bullish / bearish / neutral
    reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)
    tickers_mentioned: Mapped[list | None] = mapped_column(JSON, nullable=True)
    sectors_mentioned: Mapped[list | None] = mapped_column(JSON, nullable=True)
    llm_provider: Mapped[str] = mapped_column(String(20), nullable=False)
    llm_model: Mapped[str] = mapped_column(String(80), nullable=False)
    scored_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    article: Mapped["NewsArticle"] = relationship(  # type: ignore[name-defined]  # noqa: F821
        "NewsArticle", back_populates="sentiment_scores"
    )
    ticker: Mapped["Ticker | None"] = relationship(  # type: ignore[name-defined]  # noqa: F821
        "Ticker", back_populates="sentiment_scores"
    )

    def __repr__(self) -> str:
        return f"<SentimentScore article={self.article_id} ticker={self.ticker_id} score={self.score:.2f}>"
