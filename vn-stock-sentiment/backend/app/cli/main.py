"""
CLI entry point for the VN Stock Sentiment agent.

Usage examples:
  python -m app.cli.main fetch --source cafef
  python -m app.cli.main fetch --all
  python -m app.cli.main score --pending --limit 20
  python -m app.cli.main score --article-id 42
  python -m app.cli.main rank --window 7d
  python -m app.cli.main rank --window 1d --type sector
  python -m app.cli.main news --limit 10 --unscored
  python -m app.cli.main seed-tickers
  python -m app.cli.main init-db
"""
from __future__ import annotations

import asyncio
import sys

import click
from rich.console import Console
from rich.table import Table

console = Console()


@click.group()
def cli():
    """VN Stock Sentiment CLI - fetch, score, and rank Vietnamese financial news."""


# ---------------------------------------------------------------------------
# init-db
# ---------------------------------------------------------------------------
@cli.command("init-db")
def init_db():
    """Create all database tables (runs Alembic migrations)."""
    from app.core.database import engine, Base
    import app.models  # noqa: F401  register all models

    console.print("[bold green]Creating database tables...[/]")
    Base.metadata.create_all(bind=engine)
    console.print("[bold green]Done.[/]")


# ---------------------------------------------------------------------------
# seed-tickers
# ---------------------------------------------------------------------------
@cli.command("seed-tickers")
def seed_tickers():
    """Seed the database with common Vietnamese stock tickers and sectors."""
    from app.core.database import SessionLocal
    from app.models.ticker import Ticker
    from app.models.sector import Sector

    SECTORS = [
        ("Banking", "Ngân hàng"),
        ("Real Estate", "Bất động sản"),
        ("Consumer Goods", "Hàng tiêu dùng"),
        ("Energy", "Năng lượng"),
        ("Technology", "Công nghệ"),
        ("Steel & Materials", "Thép & Vật liệu"),
        ("Retail", "Bán lẻ"),
        ("Logistics", "Vận tải & Logistics"),
        ("Insurance", "Bảo hiểm"),
        ("Agriculture", "Nông nghiệp"),
    ]

    TICKERS = [
        ("VIC", "Vingroup", "Real Estate"),
        ("VHM", "Vinhomes", "Real Estate"),
        ("VCB", "Vietcombank", "Banking"),
        ("BID", "BIDV", "Banking"),
        ("CTG", "VietinBank", "Banking"),
        ("TCB", "Techcombank", "Banking"),
        ("MBB", "MB Bank", "Banking"),
        ("VPB", "VPBank", "Banking"),
        ("ACB", "ACB", "Banking"),
        ("HPG", "Hoa Phat Group", "Steel & Materials"),
        ("NVL", "Novaland", "Real Estate"),
        ("PDR", "Phat Dat Real Estate", "Real Estate"),
        ("VNM", "Vinamilk", "Consumer Goods"),
        ("SAB", "Sabeco", "Consumer Goods"),
        ("MSN", "Masan Group", "Consumer Goods"),
        ("MWG", "Mobile World", "Retail"),
        ("FPT", "FPT Corporation", "Technology"),
        ("GAS", "PetroVietnam Gas", "Energy"),
        ("PLX", "Petrolimex", "Energy"),
        ("POW", "PetroVietnam Power", "Energy"),
        ("DXG", "Dat Xanh Group", "Real Estate"),
        ("KDH", "Khang Dien House", "Real Estate"),
        ("REE", "REE Corporation", "Energy"),
        ("PNJ", "Phu Nhuan Jewelry", "Retail"),
        ("VJC", "VietJet Air", "Logistics"),
        ("HVN", "Vietnam Airlines", "Logistics"),
        ("GMD", "Gemadept", "Logistics"),
        ("STB", "Sacombank", "Banking"),
        ("SHB", "SHB Bank", "Banking"),
        ("EIB", "Eximbank", "Banking"),
    ]

    db = SessionLocal()
    try:
        # Upsert sectors
        sector_map: dict[str, int] = {}
        for name, name_vi in SECTORS:
            s = db.query(Sector).filter(Sector.name == name).first()
            if not s:
                s = Sector(name=name, name_vi=name_vi)
                db.add(s)
                db.flush()
                console.print(f"  + Sector: [cyan]{name}[/]")
            sector_map[name] = s.id

        # Upsert tickers
        for symbol, company_name, sector_name in TICKERS:
            t = db.query(Ticker).filter(Ticker.symbol == symbol).first()
            if not t:
                t = Ticker(
                    symbol=symbol,
                    company_name=company_name,
                    sector_id=sector_map.get(sector_name),
                )
                db.add(t)
                console.print(f"  + Ticker: [yellow]{symbol}[/] - {company_name}")

        db.commit()
        console.print(f"\n[bold green]Seeded {len(TICKERS)} tickers and {len(SECTORS)} sectors.[/]")
    except Exception as exc:
        db.rollback()
        console.print(f"[bold red]Error: {exc}[/]")
        sys.exit(1)
    finally:
        db.close()


# ---------------------------------------------------------------------------
# fetch
# ---------------------------------------------------------------------------
@cli.command("fetch")
@click.option("--source", default=None, help="Source name to fetch (e.g. cafef, vnexpress)")
@click.option("--all", "fetch_all", is_flag=True, default=False, help="Fetch from all sources")
@click.option("--limit", default=50, show_default=True, help="Max articles per source")
def fetch(source: str | None, fetch_all: bool, limit: int):
    """Fetch latest news articles and save to the database."""
    from app.scrapers import ALL_SCRAPERS, BaseScraper
    from app.core.database import SessionLocal
    from app.models.news import NewsArticle
    from sqlalchemy.exc import IntegrityError

    if not source and not fetch_all:
        console.print("[bold red]Provide --source NAME or --all[/]")
        sys.exit(1)

    scrapers_to_run = ALL_SCRAPERS if fetch_all else [
        s for s in ALL_SCRAPERS if s.source_name == source
    ]
    if not scrapers_to_run:
        console.print(f"[bold red]Unknown source: {source}[/]")
        sys.exit(1)

    async def _run():
        total_new = 0
        for scraper_cls in scrapers_to_run:
            console.print(f"\n[bold blue]Fetching from {scraper_cls.source_name}...[/]")
            db = SessionLocal()
            new_count = 0
            try:
                async with scraper_cls() as scraper:
                    async for article_data in scraper.scrape(limit=limit):
                        existing = db.query(NewsArticle).filter(NewsArticle.url == article_data.url).first()
                        if existing:
                            continue
                        article = NewsArticle(
                            url=article_data.url,
                            title=article_data.title,
                            summary=article_data.summary,
                            content=article_data.content,
                            source=article_data.source,
                            author=article_data.author,
                            published_at=article_data.published_at,
                            language=article_data.language,
                            is_scored=False,
                        )
                        db.add(article)
                        try:
                            db.commit()
                            new_count += 1
                            console.print(f"  [green]+[/] {article_data.title[:80]}")
                        except IntegrityError:
                            db.rollback()
            except Exception as exc:
                console.print(f"  [red]Error: {exc}[/]")
            finally:
                db.close()
            console.print(f"  [bold]{new_count} new articles saved.[/]")
            total_new += new_count
        return total_new

    total = asyncio.run(_run())
    console.print(f"\n[bold green]Total new articles: {total}[/]")


# ---------------------------------------------------------------------------
# score
# ---------------------------------------------------------------------------
@cli.command("score")
@click.option("--pending", "score_pending", is_flag=True, default=False, help="Score all unscored articles")
@click.option("--article-id", default=None, type=int, help="Score a specific article by ID")
@click.option("--limit", default=20, show_default=True, help="Max articles to score (with --pending)")
@click.option("--provider", default=None, type=click.Choice(["gemini", "claude"]), help="Override LLM provider")
def score(score_pending: bool, article_id: int | None, limit: int, provider: str | None):
    """Run LLM sentiment scoring on news articles."""
    from app.core.database import SessionLocal
    from app.core.llm import score_article as _score
    from app.models.news import NewsArticle
    from app.models.sentiment import SentimentScore
    from app.models.ticker import Ticker
    from app.models.sector import Sector

    if not score_pending and article_id is None:
        console.print("[bold red]Provide --pending or --article-id ID[/]")
        sys.exit(1)

    async def _do_score(articles: list[NewsArticle], db) -> int:
        total_saved = 0
        for article in articles:
            console.print(f"\n  Scoring: [cyan]{article.title[:70]}[/]")
            try:
                result = await _score(
                    title=article.title,
                    summary=article.summary,
                    content=article.content,
                    provider=provider,
                )
                label_color = {"bullish": "green", "bearish": "red", "neutral": "yellow"}.get(result.label, "white")
                console.print(
                    f"  [{label_color}]{result.label.upper()}[/] score={result.score:+.2f} "
                    f"conf={result.confidence:.0%} | {result.reasoning[:80]}"
                )
                if result.tickers_mentioned:
                    console.print(f"  Tickers: {', '.join(result.tickers_mentioned)}")
                if result.sectors_mentioned:
                    console.print(f"  Sectors: {', '.join(result.sectors_mentioned)}")

                # Persist scores (reuse logic from task)
                def _resolve_ticker(sym: str) -> Ticker | None:
                    return db.query(Ticker).filter(Ticker.symbol == sym.upper()).first()

                def _resolve_sector(name: str) -> Sector | None:
                    return db.query(Sector).filter(Sector.name.ilike(f"%{name}%")).first()

                for sym in result.tickers_mentioned or []:
                    t = _resolve_ticker(sym)
                    db.add(SentimentScore(
                        article_id=article.id, ticker_id=t.id if t else None,
                        score=result.score, confidence=result.confidence, label=result.label,
                        reasoning=result.reasoning, tickers_mentioned=result.tickers_mentioned,
                        sectors_mentioned=result.sectors_mentioned,
                        llm_provider=result.llm_provider, llm_model=result.llm_model,
                    ))
                    total_saved += 1

                for sname in result.sectors_mentioned or []:
                    s = _resolve_sector(sname)
                    db.add(SentimentScore(
                        article_id=article.id, sector_id=s.id if s else None,
                        score=result.score, confidence=result.confidence, label=result.label,
                        reasoning=result.reasoning, tickers_mentioned=result.tickers_mentioned,
                        sectors_mentioned=result.sectors_mentioned,
                        llm_provider=result.llm_provider, llm_model=result.llm_model,
                    ))
                    total_saved += 1

                if not result.tickers_mentioned and not result.sectors_mentioned:
                    db.add(SentimentScore(
                        article_id=article.id, score=result.score, confidence=result.confidence,
                        label=result.label, reasoning=result.reasoning,
                        tickers_mentioned=[], sectors_mentioned=[],
                        llm_provider=result.llm_provider, llm_model=result.llm_model,
                    ))
                    total_saved += 1

                article.is_scored = True
                db.commit()
            except Exception as exc:
                db.rollback()
                console.print(f"  [red]Error scoring article {article.id}: {exc}[/]")
        return total_saved

    db = SessionLocal()
    try:
        if article_id is not None:
            articles = db.query(NewsArticle).filter(NewsArticle.id == article_id).all()
        else:
            articles = (
                db.query(NewsArticle)
                .filter(NewsArticle.is_scored == False)  # noqa: E712
                .limit(limit)
                .all()
            )

        if not articles:
            console.print("[yellow]No articles to score.[/]")
            return

        console.print(f"[bold]Scoring {len(articles)} articles...[/]")
        total_saved = asyncio.run(_do_score(articles, db))
        console.print(f"\n[bold green]Saved {total_saved} sentiment scores.[/]")
    finally:
        db.close()


# ---------------------------------------------------------------------------
# rank
# ---------------------------------------------------------------------------
@cli.command("rank")
@click.option("--window", default="1d", type=click.Choice(["1d", "7d", "30d"]), show_default=True)
@click.option("--type", "entity_type", default="ticker", type=click.Choice(["ticker", "sector", "all"]))
@click.option("--top", default=20, show_default=True, help="Number of top/bottom entries to show")
def rank(window: str, entity_type: str, top: int):
    """Show sentiment ranking leaderboard."""
    from app.core.database import SessionLocal
    from app.models.ranking import SentimentRanking
    from app.tasks.aggregate import aggregate_all

    # Recompute first
    console.print("[bold blue]Recomputing rankings...[/]")
    aggregate_all()

    db = SessionLocal()
    try:
        types = ["ticker", "sector"] if entity_type == "all" else [entity_type]
        for etype in types:
            rows = (
                db.query(SentimentRanking)
                .filter(SentimentRanking.entity_type == etype, SentimentRanking.window == window)
                .order_by(SentimentRanking.avg_score.desc(), SentimentRanking.computed_at.desc())
                .limit(top)
                .all()
            )

            table = Table(title=f"{etype.upper()} Sentiment Ranking ({window})", show_lines=True)
            table.add_column("Rank", style="dim", width=5)
            table.add_column("Symbol / Sector", style="bold")
            table.add_column("Avg Score", justify="right")
            table.add_column("Label")
            table.add_column("Articles", justify="right")
            table.add_column("Bull", justify="right", style="green")
            table.add_column("Bear", justify="right", style="red")
            table.add_column("Momentum", justify="right")

            for i, r in enumerate(rows, start=1):
                avg = r.avg_score
                label_str = (
                    "[green]BULLISH[/]" if avg > 0.1 else
                    "[red]BEARISH[/]" if avg < -0.1 else
                    "[yellow]NEUTRAL[/]"
                )
                momentum_str = ""
                if r.momentum is not None:
                    sign = "+" if r.momentum >= 0 else ""
                    color = "green" if r.momentum > 0 else "red"
                    momentum_str = f"[{color}]{sign}{r.momentum:.2f}[/]"

                table.add_row(
                    str(i),
                    r.entity_label,
                    f"{avg:+.3f}",
                    label_str,
                    str(r.article_count),
                    str(r.bullish_count),
                    str(r.bearish_count),
                    momentum_str,
                )
            console.print(table)
    finally:
        db.close()


# ---------------------------------------------------------------------------
# news
# ---------------------------------------------------------------------------
@cli.command("news")
@click.option("--limit", default=20, show_default=True)
@click.option("--source", default=None)
@click.option("--unscored", is_flag=True, default=False, help="Show only unscored articles")
def news(limit: int, source: str | None, unscored: bool):
    """List recently fetched news articles."""
    from app.core.database import SessionLocal
    from app.models.news import NewsArticle

    db = SessionLocal()
    try:
        q = db.query(NewsArticle)
        if source:
            q = q.filter(NewsArticle.source == source)
        if unscored:
            q = q.filter(NewsArticle.is_scored == False)  # noqa: E712
        articles = q.order_by(NewsArticle.fetched_at.desc()).limit(limit).all()

        table = Table(title=f"News Articles (limit={limit})", show_lines=True)
        table.add_column("ID", width=5)
        table.add_column("Source", width=20)
        table.add_column("Title")
        table.add_column("Scored", width=6)
        table.add_column("Published", width=20)

        for a in articles:
            scored_str = "[green]YES[/]" if a.is_scored else "[red]NO[/]"
            pub = a.published_at.strftime("%Y-%m-%d %H:%M") if a.published_at else "—"
            table.add_row(str(a.id), a.source, a.title[:80], scored_str, pub)

        console.print(table)
        console.print(f"Total: {len(articles)} articles shown")
    finally:
        db.close()


if __name__ == "__main__":
    cli()
