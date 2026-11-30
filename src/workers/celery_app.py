from celery import Celery  # type: ignore[import-untyped]

from src.config import setting
from src.workers.schedule import BEAT_SCHEDULE

celery_app = Celery(
    "celery_task", broker=setting.RABBITMQ_URL, include=["src.workers.tasks.request"]
)

celery_app.conf.beat_schedule = BEAT_SCHEDULE
celery_app.conf.timezone = "UTC"
