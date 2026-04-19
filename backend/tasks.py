import logging

from .celery_app import celery_app
from .pipeline.runner import run_generation

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, name="synthface.generate")
def generate_task(self, job_id: str, payload: dict) -> dict:
    run_generation(job_id, payload)
    return {"job_id": job_id}
