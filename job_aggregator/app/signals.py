from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.core.cache import cache
from job_aggregator.app.models import Job, SavedJob, ExportJob
import logging

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Job)
def job_saved_handler(sender, instance, created, **kwargs):
    """Handle job save events."""
    if created:
        logger.info(f"New job created: {instance.title}")
    else:
        logger.info(f"Job updated: {instance.title}")

    # Invalidate related caches
    cache.delete_pattern("job_search:*")
    cache.delete_pattern("recent_jobs:*")
    cache.delete_pattern("job_stats:*")


@receiver(post_delete, sender=Job)
def job_deleted_handler(sender, instance, **kwargs):
    """Handle job delete events."""
    logger.info(f"Job deleted: {instance.title}")

    # Invalidate related caches
    cache.delete_pattern("job_search:*")
    cache.delete_pattern("recent_jobs:*")
    cache.delete_pattern("job_stats:*")


@receiver(post_save, sender=SavedJob)
def saved_job_handler(sender, instance, created, **kwargs):
    """Handle saved job events."""
    if created:
        logger.info(f"Job saved by user {instance.user.email}: {instance.job.title}")
    else:
        logger.info(
            f"Saved job updated by user {instance.user.email}: {instance.job.title}"
        )

    # Invalidate user's saved jobs cache
    cache.delete_pattern(f"saved_jobs:{instance.user.id}:*")


@receiver(post_delete, sender=SavedJob)
def saved_job_deleted_handler(sender, instance, **kwargs):
    """Handle saved job delete events."""
    logger.info(
        f"Saved job deleted by user {instance.user.email}: {instance.job.title}"
    )

    # Invalidate user's saved jobs cache
    cache.delete_pattern(f"saved_jobs:{instance.user.id}:*")


@receiver(post_save, sender=ExportJob)
def export_job_handler(sender, instance, created, **kwargs):
    """Handle export job events."""
    if created:
        logger.info(f"Export job created for user {instance.user.email}")
    else:
        logger.info(
            f"Export job updated for user {instance.user.email}: {instance.status}"
        )
