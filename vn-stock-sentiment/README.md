# VN Stock Sentiment Agent

A full-stack financial news sentiment analysis system for the Vietnamese stock market.

**LLM-powered** news ingestion → sentiment scoring → signal ranking, with a live React dashboard.

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      Docker Compose                      │
│                                                          │
│  ┌──────────┐   ┌──────────┐   ┌──────────┐            │
│  │ FastAPI  │   │  Celery  │   │  Celery  │            │
│  │   API   │   │  Worker  │   │   Beat   │            │
│  └────┬─────┘   └────┬─────┘   └────┬─────┘           │
│       │              │              │                   │
│  ┌────▼──────────────▼──────────────▼─────┐            │
│  │           PostgreSQL + Redis            │            │
│  └─────────────────────────────────────────┘           │
│                                                          │
│  ┌──────────────────────────────────────────┐           │
│  │         React Frontend (Vite)            │           │
│  └──────────────────────────────────────────┘           │
└─────────────────────────────────────────────────────────┘
```

### Data Pipeline

```
News Sources (RSS/HTML)
    CafeF · VnExpress · Vietstock · TinnhanhCK · NDH
         │
         ▼ [Celery beat, every 30 min]
   NewsArticle DB (PostgreSQL)
         │
         ▼ [Celery worker → LLM API]
   SentimentScore (per ticker / sector)
     score ∈ [-1.0, +1.0]  label  reasoning
         │
         ▼ [Celery aggregate task]
   SentimentRanking (1d / 7d / 30d windows)
         │
         ▼
   FastAPI REST endpoints
         │
         ▼
   React Dashboard
```

---

## Quick Start

### 1. Configure environment

```bash
cd backend
cp .env.example .env
# Edit .env and set your GEMINI_API_KEY or ANTHROPIC_API_KEY
```

### 2. Start with Docker Compose

```bash
docker compose up --build
```

Services:
| URL | Service |
|-----|---------|
| http://localhost:5173 | React Dashboard |
| http://localhost:8000/docs | FastAPI Swagger UI |
| http://localhost:5555 | Flower (Celery monitor) |

The API container automatically runs Alembic migrations and seeds tickers/sectors on first start.

---

## CLI Usage

Run CLI commands inside the backend container:

```bash
docker compose exec api python -m app.cli.main --help
```

### Fetch news

```bash
# Fetch from all sources
python -m app.cli.main fetch --all

# Fetch from specific source
python -m app.cli.main fetch --source cafef --limit 30
```

### Score news with LLM

```bash
# Score all unscored articles (20 at a time, uses configured LLM_PROVIDER)
python -m app.cli.main score --pending --limit 20

# Score with explicit provider override
python -m app.cli.main score --pending --provider gemini
python -m app.cli.main score --pending --provider claude

# Score a specific article by ID
python -m app.cli.main score --article-id 42
```

### View rankings

```bash
# Ticker leaderboard for last 24h
python -m app.cli.main rank --window 1d --type ticker

# Sector ranking for 7 days
python -m app.cli.main rank --window 7d --type sector

# Both tickers and sectors
python -m app.cli.main rank --window 30d --type all --top 30
```

### View news

```bash
# List latest 20 articles
python -m app.cli.main news

# Unscored articles from cafef
python -m app.cli.main news --source cafef --unscored --limit 50
```

### Database management

```bash
# Initialize DB tables
python -m app.cli.main init-db

# Seed 30 common VN tickers and 10 sectors
python -m app.cli.main seed-tickers
```

---

## Dashboard Pages

| Page | URL | Description |
|------|-----|-------------|
| Leaderboard | `/` | Top bullish/bearish tickers & sectors by window |
| Sector Heatmap | `/heatmap` | Color-coded grid of sector sentiment |
| News Feed | `/news` | Paginated articles with scoring status |
| Article Detail | `/news/:id` | Full article + all LLM scores + reasoning |
| Tickers | `/tickers` | Searchable ticker grid |
| Ticker Detail | `/tickers/:symbol` | Trend chart, recent news, score history |

---

## API Endpoints

```
GET  /api/v1/rankings/leaderboard   ?window=1d&entity_type=ticker&order=bullish
GET  /api/v1/rankings/heatmap       ?window=7d
GET  /api/v1/news                   ?page=1&page_size=20&source=cafef
GET  /api/v1/news/{id}
GET  /api/v1/tickers
GET  /api/v1/tickers/{symbol}
GET  /api/v1/tickers/{symbol}/news
GET  /api/v1/tickers/{symbol}/trend ?window=7d
GET  /api/v1/tickers/{symbol}/scores
GET  /api/v1/sectors
GET  /api/v1/sectors/{id}/trend
POST /api/v1/tasks/fetch            ?source=all
POST /api/v1/tasks/score
POST /api/v1/tasks/aggregate
GET  /api/v1/tasks/status/{task_id}
```

---

## Sentiment Score Model

| Range | Label | Meaning |
|-------|-------|---------|
| +0.5 to +1.0 | BULLISH | Strong positive signal |
| +0.1 to +0.5 | BULLISH | Mild positive signal |
| -0.1 to +0.1 | NEUTRAL | No clear directional signal |
| -0.5 to -0.1 | BEARISH | Mild negative signal |
| -1.0 to -0.5 | BEARISH | Strong negative signal |

Momentum = `avg_score(current_window) - avg_score(previous_window)`

---

## Adding New News Sources

1. Create `backend/app/scrapers/my_source.py` inheriting `BaseScraper`
2. Implement `get_article_urls()` and `parse_article()`
3. Add to `ALL_SCRAPERS` in `backend/app/scrapers/__init__.py`

---

## LLM Provider Configuration

Set in `.env`:

```env
LLM_PROVIDER=gemini       # or "claude"
GEMINI_API_KEY=...
ANTHROPIC_API_KEY=...
LLM_MODEL_GEMINI=gemini-1.5-flash
LLM_MODEL_CLAUDE=claude-3-haiku-20240307
```

The CLI `score` command accepts `--provider gemini` or `--provider claude` to override per-run.
