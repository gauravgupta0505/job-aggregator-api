import os
from celery import Celery
from django.conf import settings
from celery.schedules import crontab


# Set the default Django settings module for the 'celery' program.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "job_aggregator.settings")
app = Celery("job_aggregator")
# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
app.config_from_object("django.conf:settings", namespace="CELERY")

# Load task modules from all registered Django apps.
app.autodiscover_tasks(lambda: settings.INSTALLED_APPS)

# Configure Celery Beat schedule
app.conf.beat_schedule = {
    # DAILY TASKS (Every day)
    "scrape-linkedin-daily": {
        "task": "job_aggregator.app.tasks.scrape_linkedin_jobs_task",
        "schedule": crontab(hour=6, minute=0),  # 6 AM daily
        "kwargs": {
            "keywords": "software engineer",
            "location": "United States",
            "max_jobs": 50,
            "max_pages": 5,
        },
    },
    "scrape-naukri-daily": {
        "task": "job_aggregator.app.tasks.scrape_naukri_jobs_task",
        "schedule": crontab(hour=7, minute=0),
        "kwargs": {
            "keywords": "software engineer",
            "location": "India",
            "max_jobs": 50,
            "max_pages": 5,
        },
    },
    "cleanup-orphaned-saved-jobs-daily": {
        "task": "job_aggregator.app.tasks.cleanup_orphaned_saved_jobs_task",
        "schedule": crontab(hour=3, minute=0),
    },
    "update-search-vectors-daily": {
        "task": "job_aggregator.app.tasks.update_job_search_vectors_task",
        "schedule": crontab(hour=4, minute=0),
    },
    "prune-old-jobs-weekly": {
        "task": "job_aggregator.app.tasks.prune_old_jobs_task",
        "schedule": crontab(hour=1, minute=0, day_of_week=0),
        "kwargs": {"days_old": 90},
    },
    "cleanup-old-exports-weekly": {
        "task": "job_aggregator.app.tasks.cleanup_old_exports_task",
        "schedule": crontab(hour=4, minute=0, day_of_week=0),
    }
}

# Configure Celery settings
app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
    worker_disable_rate_limits=False,
    task_always_eager=False,  # Set to True for testing
    task_eager_propagates=True,
    result_expires=3600,  # 1 hour
    result_backend_transport_options={
        "master_name": "mymaster",
        "visibility_timeout": 3600,
    },
    broker_connection_retry_on_startup=True,
    broker_connection_retry=True,
    broker_connection_max_retries=10,
    task_routes={
        # Main scraping tasks
        "job_aggregator.app.tasks.scrape_jobs_task": {"queue": "scraping"},
        "job_aggregator.app.tasks.scrape_linkedin_jobs_task": {"queue": "scraping"},
        "job_aggregator.app.tasks.scrape_naukri_jobs_task": {"queue": "scraping"},
        "job_aggregator.app.tasks.scrape_multiple_sources_task": {"queue": "scraping"},
        # Export and maintenance tasks
        "job_aggregator.app.tasks.export_jobs_task": {"queue": "export"},
        "job_aggregator.app.tasks.cleanup_old_exports_task": {"queue": "maintenance"},
        "job_aggregator.app.tasks.update_job_search_vectors_task": {
            "queue": "maintenance"
        },
        "job_aggregator.app.tasks.cache_warmup_task": {"queue": "maintenance"},
        "job_aggregator.app.tasks.prune_old_jobs_task": {"queue": "maintenance"},
        "job_aggregator.app.tasks.cleanup_orphaned_saved_jobs_task": {
            "queue": "maintenance"
        },
    },
    task_default_queue="default",
    task_default_exchange="default",
    task_default_routing_key="default",
)


@app.task(bind=True)
def debug_task(self):
    """Debug task for testing Celery."""
    print(f"Request: {self.request!r}")
