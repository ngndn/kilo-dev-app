from datetime import datetime
from sqlalchemy import String, DateTime, func, Text, Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Sector(Base):
    """A Vietnamese stock market sector (e.g. Banking, Real Estate)."""

    __tablename__ = "sectors"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    name_vi: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    tickers: Mapped[list["Ticker"]] = relationship(  # type: ignore[name-defined]  # noqa: F821
        "Ticker",
        primaryjoin="Sector.id == foreign(Ticker.sector_id)",
        back_populates=None,
    )

    def __repr__(self) -> str:
        return f"<Sector {self.name}>"
