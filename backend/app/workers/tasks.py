import logging

from app.workers.celery_app import celery_app
from app.database import SessionLocal
from app.services.resume_parse_pipeline import process_resume

logger = logging.getLogger("wiserecruitment")


@celery_app.task(bind=True, max_retries=2)
def parse_resume_task(self, resume_id: int):
    db = SessionLocal()
    try:
        return process_resume(db, resume_id)
    except Exception as exc:
        logger.error(f"Parse task failed for resume {resume_id}: {exc}")
        raise self.retry(exc=exc, countdown=30)
    finally:
        db.close()
