from celery import Celery

from app.core.config import settings

celery_app = Celery("mycroft", broker=settings.REDIS_URL, backend=settings.REDIS_URL)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)

celery_app.conf.beat_schedule = {
    "discover-episodes": {
        "task": "app.tasks.pipeline.discover_new_episodes",
        "schedule": settings.POLL_INTERVAL_HOURS * 3600,
    },
    "update-theme-velocities": {
        "task": "app.tasks.pipeline.update_velocities_task",
        "schedule": 3600,  # hourly
    },
}
