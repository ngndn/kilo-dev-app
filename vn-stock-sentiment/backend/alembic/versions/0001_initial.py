"""Initial schema

Revision ID: 0001
Revises:
Create Date: 2026-02-27
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "sectors",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("name_vi", sa.String(100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_index("ix_sectors_name", "sectors", ["name"])

    op.create_table(
        "tickers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("symbol", sa.String(20), nullable=False),
        sa.Column("company_name", sa.String(255), nullable=False),
        sa.Column("sector_id", sa.Integer(), nullable=True),
        sa.Column("exchange", sa.String(10), nullable=False, server_default="HOSE"),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("symbol"),
    )
    op.create_index("ix_tickers_symbol", "tickers", ["symbol"])
    op.create_index("ix_tickers_sector_id", "tickers", ["sector_id"])

    op.create_table(
        "news_articles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("url", sa.String(1024), nullable=False),
        sa.Column("title", sa.String(512), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("content", sa.Text(), nullable=True),
        sa.Column("source", sa.String(50), nullable=False),
        sa.Column("author", sa.String(255), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("is_scored", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("language", sa.String(5), nullable=False, server_default="vi"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("url", name="uq_news_url"),
    )
    op.create_index("ix_news_articles_url", "news_articles", ["url"])
    op.create_index("ix_news_articles_source", "news_articles", ["source"])
    op.create_index("ix_news_articles_published_at", "news_articles", ["published_at"])
    op.create_index("ix_news_articles_is_scored", "news_articles", ["is_scored"])

    op.create_table(
        "sentiment_scores",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("article_id", sa.Integer(), nullable=False),
        sa.Column("ticker_id", sa.Integer(), nullable=True),
        sa.Column("sector_id", sa.Integer(), nullable=True),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("label", sa.String(20), nullable=False),
        sa.Column("reasoning", sa.Text(), nullable=True),
        sa.Column("tickers_mentioned", sa.JSON(), nullable=True),
        sa.Column("sectors_mentioned", sa.JSON(), nullable=True),
        sa.Column("llm_provider", sa.String(20), nullable=False),
        sa.Column("llm_model", sa.String(80), nullable=False),
        sa.Column("scored_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["article_id"], ["news_articles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["ticker_id"], ["tickers.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["sector_id"], ["sectors.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_sentiment_scores_article_id", "sentiment_scores", ["article_id"])
    op.create_index("ix_sentiment_scores_ticker_id", "sentiment_scores", ["ticker_id"])
    op.create_index("ix_sentiment_scores_sector_id", "sentiment_scores", ["sector_id"])

    op.create_table(
        "sentiment_rankings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("entity_type", sa.String(10), nullable=False),
        sa.Column("entity_id", sa.Integer(), nullable=False),
        sa.Column("entity_label", sa.String(100), nullable=False),
        sa.Column("window", sa.String(10), nullable=False),
        sa.Column("avg_score", sa.Float(), nullable=False),
        sa.Column("article_count", sa.Integer(), nullable=False),
        sa.Column("bullish_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("bearish_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("neutral_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("momentum", sa.Float(), nullable=True),
        sa.Column("computed_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("entity_type", "entity_id", "window", "computed_at", name="uq_ranking_snapshot"),
    )
    op.create_index("ix_sentiment_rankings_entity_type", "sentiment_rankings", ["entity_type"])
    op.create_index("ix_sentiment_rankings_entity_id", "sentiment_rankings", ["entity_id"])
    op.create_index("ix_sentiment_rankings_window", "sentiment_rankings", ["window"])
    op.create_index("ix_sentiment_rankings_computed_at", "sentiment_rankings", ["computed_at"])


def downgrade() -> None:
    op.drop_table("sentiment_rankings")
    op.drop_table("sentiment_scores")
    op.drop_table("news_articles")
    op.drop_table("tickers")
    op.drop_table("sectors")
