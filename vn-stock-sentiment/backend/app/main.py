"""FastAPI application entry point."""
from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings

# Register all models so Alembic / SQLAlchemy sees them
import app.models  # noqa: F401

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

app = FastAPI(
    title="VN Stock Sentiment API",
    description="Sentiment signal ranking for the Vietnamese stock market",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
from app.api.rankings import router as rankings_router
from app.api.news import router as news_router
from app.api.tickers import router as tickers_router
from app.api.sectors import router as sectors_router
from app.api.tasks_api import router as tasks_router

app.include_router(rankings_router, prefix="/api/v1")
app.include_router(news_router, prefix="/api/v1")
app.include_router(tickers_router, prefix="/api/v1")
app.include_router(sectors_router, prefix="/api/v1")
app.include_router(tasks_router, prefix="/api/v1")


@app.get("/health")
def health():
    return {"status": "ok", "service": "vn-stock-sentiment-api"}
