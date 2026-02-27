from datetime import datetime
from sqlalchemy import String, DateTime, func, Text, Boolean, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class NewsArticle(Base):
    """A scraped news article from a Vietnamese financial news source."""

    __tablename__ = "news_articles"
    __table_args__ = (UniqueConstraint("url", name="uq_news_url"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    url: Mapped[str] = mapped_column(String(1024), nullable=False, unique=True, index=True)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    author: Mapped[str | None] = mapped_column(String(255), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    is_scored: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    language: Mapped[str] = mapped_column(String(5), default="vi")

    # Relationships
    sentiment_scores: Mapped[list["SentimentScore"]] = relationship(  # type: ignore[name-defined]  # noqa: F821
        "SentimentScore", back_populates="article", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<NewsArticle id={self.id} source={self.source!r} title={self.title[:40]!r}>"
