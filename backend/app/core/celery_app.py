from celery import Celery
from celery.schedules import crontab
from app.core.config import settings

celery_app = Celery(
    "cloudops_worker",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    imports=['app.worker.tasks']
)

# Configure Periodic Tasks (Celery Beat)
celery_app.conf.beat_schedule = {
    'collect-metrics-every-5-minutes': {
        'task': 'app.worker.tasks.collect_metrics_task',
        'schedule': crontab(minute='*/5'),
    },
    'scan-incidents-every-15-minutes': {
        'task': 'app.worker.tasks.scan_incidents_task',
        'schedule': crontab(minute='*/15'),
    },
    'calculate-costs-daily': {
        'task': 'app.worker.tasks.calculate_costs_task',
        'schedule': crontab(hour=0, minute=0), # Midnight every day
    },
}
