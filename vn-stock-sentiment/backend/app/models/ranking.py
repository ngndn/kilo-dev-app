from datetime import datetime
from sqlalchemy import String, DateTime, func, Float, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class SentimentRanking(Base):
    """
    Aggregated sentiment ranking snapshot for a ticker or sector over a time window.

    Recomputed periodically by the aggregate Celery task.
    """

    __tablename__ = "sentiment_rankings"
    __table_args__ = (
        UniqueConstraint("entity_type", "entity_id", "window", "computed_at", name="uq_ranking_snapshot"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    entity_type: Mapped[str] = mapped_column(String(10), nullable=False, index=True)  # "ticker" | "sector"
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    entity_label: Mapped[str] = mapped_column(String(100), nullable=False)  # symbol or sector name

    window: Mapped[str] = mapped_column(String(10), nullable=False, index=True)  # "1d" | "7d" | "30d"

    avg_score: Mapped[float] = mapped_column(Float, nullable=False)
    article_count: Mapped[int] = mapped_column(Integer, nullable=False)
    bullish_count: Mapped[int] = mapped_column(Integer, default=0)
    bearish_count: Mapped[int] = mapped_column(Integer, default=0)
    neutral_count: Mapped[int] = mapped_column(Integer, default=0)
    momentum: Mapped[float | None] = mapped_column(Float, nullable=True)  # score change vs prev window

    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )

    # Polymorphic relationship helpers (resolved at query time, not ORM-level)
    ticker: Mapped["Ticker | None"] = relationship(  # type: ignore[name-defined]  # noqa: F821
        "Ticker",
        primaryjoin="and_(SentimentRanking.entity_type=='ticker', foreign(SentimentRanking.entity_id)==Ticker.id)",
        back_populates="rankings",
        overlaps="rankings",
        viewonly=True,
    )

    def __repr__(self) -> str:
        return (
            f"<SentimentRanking {self.entity_type}={self.entity_label} "
            f"window={self.window} avg={self.avg_score:.2f}>"
        )
