from datetime import datetime
from sqlalchemy import String, DateTime, func, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Ticker(Base):
    """A Vietnamese stock ticker symbol (e.g. VIC, VNM, HPG)."""

    __tablename__ = "tickers"

    id: Mapped[int] = mapped_column(primary_key=True)
    symbol: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    company_name: Mapped[str] = mapped_column(String(255), nullable=False)
    sector_id: Mapped[int | None] = mapped_column(
        nullable=True,
        index=True,
    )
    exchange: Mapped[str] = mapped_column(String(10), default="HOSE")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    sentiment_scores: Mapped[list["SentimentScore"]] = relationship(  # type: ignore[name-defined]  # noqa: F821
        "SentimentScore", back_populates="ticker", cascade="all, delete-orphan"
    )
    rankings: Mapped[list["SentimentRanking"]] = relationship(  # type: ignore[name-defined]  # noqa: F821
        "SentimentRanking",
        back_populates="ticker",
        cascade="all, delete-orphan",
        primaryjoin="and_(SentimentRanking.entity_type=='ticker', foreign(SentimentRanking.entity_id)==Ticker.id)",
    )

    def __repr__(self) -> str:
        return f"<Ticker {self.symbol}>"
