from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "vn_sentiment",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "app.tasks.fetch_news",
        "app.tasks.score_sentiment",
        "app.tasks.aggregate",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Ho_Chi_Minh",
    enable_utc=True,
    task_track_started=True,
    worker_prefetch_multiplier=1,
    task_acks_late=True,
)

# Periodic tasks (beat schedule)
celery_app.conf.beat_schedule = {
    "fetch-all-news": {
        "task": "app.tasks.fetch_news.fetch_all_sources",
        "schedule": settings.FETCH_INTERVAL_MINUTES * 60,  # seconds
    },
    "aggregate-sentiment-rankings": {
        "task": "app.tasks.aggregate.aggregate_all",
        "schedule": settings.FETCH_INTERVAL_MINUTES * 60 + 120,  # after fetch
    },
}
