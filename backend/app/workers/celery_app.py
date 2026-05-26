from celery import Celery

from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "trms",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_routes={"app.workers.tasks.*": {"queue": "default"}},
)

celery_app.autodiscover_tasks(["app.workers"])
