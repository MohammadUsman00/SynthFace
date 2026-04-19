from celery import Celery

from .config import CELERY_BACKEND, CELERY_BROKER

celery_app = Celery(
    "synthface",
    broker=CELERY_BROKER,
    backend=CELERY_BACKEND,
    include=["backend.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    worker_prefetch_multiplier=1,
)
