"""API routes for triggering Celery tasks manually."""
from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("/fetch")
def trigger_fetch(source: str = "all"):
    """Manually trigger a news fetch task."""
    from app.tasks.fetch_news import fetch_all_sources, fetch_source
    if source == "all":
        result = fetch_all_sources.delay()
    else:
        result = fetch_source.delay(source)
    return {"task_id": result.id, "source": source}


@router.post("/score")
def trigger_score(batch_size: int = 20):
    """Manually trigger scoring of pending articles."""
    from app.tasks.score_sentiment import score_pending_articles
    result = score_pending_articles.delay(batch_size=batch_size)
    return {"task_id": result.id}


@router.post("/aggregate")
def trigger_aggregate():
    """Manually trigger ranking aggregation."""
    from app.tasks.aggregate import aggregate_all
    result = aggregate_all.delay()
    return {"task_id": result.id}


@router.get("/status/{task_id}")
def get_task_status(task_id: str):
    """Check the status of a Celery task."""
    from app.core.celery_app import celery_app
    result = celery_app.AsyncResult(task_id)
    return {
        "task_id": task_id,
        "status": result.status,
        "result": result.result if result.ready() else None,
    }
