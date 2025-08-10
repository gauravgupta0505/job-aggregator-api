from celery import shared_task
from django.db import transaction
from django.conf import settings
from django.utils import timezone
import logging
import csv
import io
from datetime import datetime, timedelta
from typing import List, Dict, Any
from django.db.models import Count

from job_aggregator.app.models import Job, SavedJob, ExportJob
from job_aggregator.app.exceptions import ExportFailedError
from job_aggregator.app.scrapers.base_scraper import ScrapingConfig
from job_aggregator.app.caches.redis_wrapper import RedisWrapper

logger = logging.getLogger(__name__)
cache_wrapper = RedisWrapper()


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_jobs_task(self):
    """
    Scrape jobs from multiple sources asynchronously using the new class-based architecture.

    This task orchestrates scraping from multiple job sources and saves results to the database.
    Each scraper runs independently, and failures in one don't affect others.
    """
    try:
        logger.info("Starting multi-source job scraping task")

        from job_aggregator.app.scrapers.linkedin_scraper import LinkedInScraper
        from job_aggregator.app.scrapers.naukri_scraper import NaukriScraper

        scraping_configs = [
            {
                "scraper_class": LinkedInScraper,
                "keywords": "software engineer",
                "location": "United States",
                "max_jobs": 50,
                "max_pages": 5,
            },
            {
                "scraper_class": NaukriScraper,
                "keywords": "software engineer",
                "location": "India",
                "max_jobs": 50,
                "max_pages": 5,
            },
        ]

        total_jobs = 0
        successful_scrapers = 0

        for config in scraping_configs:
            try:
                scraper_class = config["scraper_class"]
                scraper_name = scraper_class.__name__

                logger.info(f"Starting {scraper_name} scraping")

                scraper_config = ScrapingConfig(
                    keywords=config["keywords"],
                    location=config["location"],
                    max_jobs=config["max_jobs"],
                    max_pages=config.get("max_pages", 10),
                    delay_between_jobs=2,
                    delay_between_pages=3,
                )

                scraper = scraper_class(scraper_config)

                saved_count = scraper.run()
                total_jobs += saved_count
                successful_scrapers += 1

                logger.info(
                    f"{scraper_name}: Successfully scraped and saved {saved_count} jobs"
                )

            except Exception as e:
                logger.error(f"{scraper_class.__name__}: Scraping failed: {e}")
                continue

        try:
            default_search_params = {"keywords": "", "page": 1, "limit": 20}
            job_search_handler = cache_wrapper.get_job_search_handler(
                default_search_params
            )
            job_search_handler.invalidate_configuration()

            recent_jobs_handler = cache_wrapper.get_recent_jobs_handler()
            recent_jobs_handler.invalidate_configuration()

            job_stats_handler = cache_wrapper.get_job_stats_handler()
            job_stats_handler.invalidate_configuration()

            logger.info("Cache invalidation completed using cache handlers")
        except Exception as cache_error:
            logger.warning(f"Cache invalidation failed: {cache_error}")

        logger.info(
            f"Job scraping completed: {total_jobs} total jobs from {successful_scrapers} successful scrapers"
        )
        return {
            "total_jobs": total_jobs,
            "successful_scrapers": successful_scrapers,
            "total_configs": len(scraping_configs),
        }

    except Exception as e:
        logger.error(f"Job scraping task failed: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def export_jobs_task(self, export_id: str):
    """Export saved jobs to CSV/JSON asynchronously."""
    try:
        with transaction.atomic():
            export_job = ExportJob.objects.select_for_update().get(id=export_id)

            if export_job.status != "pending":
                logger.warning(f"Export job {export_id} is not pending")
                return

            export_job.status = "processing"
            export_job.save()

        queryset = SavedJob.objects.filter(user=export_job.user).select_related("job")

        filters = export_job.filters
        if filters.get("applied_only"):
            queryset = queryset.filter(applied_at__isnull=False)

        if filters.get("date_from"):
            queryset = queryset.filter(created_at__gte=filters["date_from"])

        if filters.get("date_to"):
            queryset = queryset.filter(created_at__lte=filters["date_to"])

        if filters.get("job_type"):
            queryset = queryset.filter(job__job_type=filters["job_type"])

        if filters.get("company"):
            queryset = queryset.filter(job__company__icontains=filters["company"])

        saved_jobs = list(queryset)

        file_content = generate_csv_export(saved_jobs)
        file_extension = "csv"
        content_type = "text/csv"

        # TODO: Due to time restraints using localstorage
        # Can upload to s3
        file_url = save_to_local_storage(file_content, export_id, file_extension)

        with transaction.atomic():
            export_job = ExportJob.objects.select_for_update().get(id=export_id)
            export_job.status = "completed"
            export_job.file_url = file_url
            export_job.completed_at = timezone.now()
            export_job.save()

        logger.info(f"Export job {export_id} completed successfully")

    except Exception as e:
        logger.error(f"Export job {export_id} failed: {e}")
        logger.error(
            f"Export job {export_id} failed with exception type: {type(e).__name__}"
        )
        import traceback

        logger.error(
            f"Export job {export_id} failed with traceback: {traceback.format_exc()}"
        )

        try:
            with transaction.atomic():
                export_job = ExportJob.objects.select_for_update().get(id=export_id)
                export_job.status = "failed"
                export_job.error_message = str(e)
                export_job.save()
        except Exception as update_error:
            logger.error(f"Failed to update export job status: {update_error}")

        raise self.retry(exc=e)


def generate_csv_export(saved_jobs: List[SavedJob]) -> str:
    """Generate CSV content for export."""
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(
        [
            "Job Title",
            "Company",
            "Location",
            "Salary",
            "Job URL",
            "Saved Date",
            "Applied Date",
            "Notes",
            "Job Type",
            "Experience Level",
        ]
    )

    for saved_job in saved_jobs:
        job = saved_job.job

        salary_range = ""
        if job.salary_min and job.salary_max:
            salary_range = (
                f"{job.salary_min:,}-{job.salary_max:,} {job.salary_currency}"
            )
        elif job.salary_min:
            salary_range = f"{job.salary_min:,}+ {job.salary_currency}"
        elif job.salary_max:
            salary_range = f"Up to {job.salary_max:,} {job.salary_currency}"

        writer.writerow(
            [
                job.title,
                job.company,
                job.location,
                salary_range,
                job.url,
                saved_job.created_at.isoformat(),
                saved_job.applied_at.isoformat() if saved_job.applied_at else None,
                saved_job.notes or "",
                job.job_type,
                job.experience_level,
            ]
        )

    return output.getvalue()


def save_to_local_storage(
    file_content: str, export_id: str, file_extension: str
) -> str:
    """Save file to local storage and return URL."""
    try:
        exports_dir = settings.BASE_DIR / "media" / "exports"
        exports_dir.mkdir(parents=True, exist_ok=True)

        file_path = exports_dir / f"{export_id}.{file_extension}"
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(file_content)

        return f"/media/exports/{export_id}.{file_extension}"

    except Exception as e:
        logger.error(f"Failed to save to local storage: {e}")
        raise ExportFailedError(f"Local storage save failed: {e}")


@shared_task(bind=True, max_retries=3, default_retry_delay=300)
def cleanup_old_exports_task(self):
    """Clean up old export files."""
    try:
        cutoff_date = timezone.now() - timedelta(days=7)
        old_exports = ExportJob.objects.filter(
            created_at__lt=cutoff_date, status__in=["completed", "failed"]
        )

        deleted_count = old_exports.count()
        old_exports.delete()

        logger.info(f"Cleaned up {deleted_count} old export jobs")

    except Exception as e:
        logger.error(f"Cleanup task failed: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def update_job_search_vectors_task(self):
    """Update search vectors for jobs."""
    try:
        from django.contrib.postgres.search import SearchVector

        # Update search vectors for jobs without them
        jobs_to_update = Job.objects.filter(search_vector__isnull=True)

        updated_count = 0
        for job in jobs_to_update:
            job.update_search_vector()
            updated_count += 1

        logger.info(f"Updated search vectors for {updated_count} jobs")

    except Exception as e:
        logger.error(f"Search vector update task failed: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_linkedin_jobs_task(
    self, keywords: str, location: str, max_jobs: int = 100, max_pages: int = 10
):
    """
    Celery task to scrape LinkedIn jobs using the new class-based architecture.

    Args:
        keywords: Job search keywords
        location: Job location
        max_jobs: Maximum number of jobs to scrape
        max_pages: Maximum number of pages to scrape
    """
    try:
        logger.info(f"Starting LinkedIn scraping task for '{keywords}' in '{location}'")

        from job_aggregator.app.scrapers.linkedin_scraper import LinkedInScraper

        config = ScrapingConfig(
            keywords=keywords,
            location=location,
            max_jobs=max_jobs,
            max_pages=max_pages,
            delay_between_jobs=2,
            delay_between_pages=3,
        )

        scraper = LinkedInScraper(config)
        saved_count = scraper.run()

        logger.info(f"LinkedIn scraping task completed. Saved {saved_count} jobs")
        return saved_count

    except Exception as exc:
        logger.error(f"LinkedIn scraping task failed: {exc}")

        if self.request.retries < self.max_retries:
            countdown = 60 * (2**self.request.retries)
            raise self.retry(countdown=countdown, exc=exc)
        else:
            logger.error(
                f"LinkedIn scraping task failed after {self.max_retries} retries"
            )
            raise


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_naukri_jobs_task(
    self, keywords: str, location: str, max_jobs: int = 100, max_pages: int = 10
):
    """
    Celery task to scrape Naukri jobs using the new class-based architecture.

    Args:
        keywords: Job search keywords
        location: Job location
        max_jobs: Maximum number of jobs to scrape
        max_pages: Maximum number of pages to scrape
    """
    try:
        logger.info(f"Starting Naukri scraping task for '{keywords}' in '{location}'")
        from job_aggregator.app.scrapers.naukri_scraper import NaukriScraper

        config = ScrapingConfig(
            keywords=keywords,
            location=location,
            max_jobs=max_jobs,
            max_pages=max_pages,
            delay_between_jobs=1,
            delay_between_pages=2,
        )

        scraper = NaukriScraper(config)
        saved_count = scraper.run()

        logger.info(f"Naukri scraping task completed. Saved {saved_count} jobs")
        return saved_count

    except Exception as exc:
        logger.error(f"Naukri scraping task failed: {exc}")

        if self.request.retries < self.max_retries:
            countdown = 60 * (2**self.request.retries)
            raise self.retry(countdown=countdown, exc=exc)
        else:
            logger.error(
                f"Naukri scraping task failed after {self.max_retries} retries"
            )
            raise


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_multiple_sources_task(self, search_config: Dict[str, Any]):
    """
    Celery task to scrape jobs from multiple sources using the new architecture.

    Args:
        search_config: Dictionary containing search parameters for different sources
        Example:
        {
            'linkedin': {
                'keywords': 'software engineer',
                'location': 'United States',
                'max_jobs': 50,
                'max_pages': 5
            },
            'naukri': {
                'keywords': 'software engineer',
                'location': 'India',
                'max_jobs': 50,
                'max_pages': 5
            }
        }
    """
    try:
        logger.info("Starting multi-source scraping task with new architecture")

        total_saved = 0
        successful_sources = 0
        source_results = {}

        if "linkedin" in search_config:
            try:
                linkedin_config = search_config["linkedin"]
                keywords = linkedin_config.get("keywords", "")
                location = linkedin_config.get("location", "")
                max_jobs = linkedin_config.get("max_jobs", 50)
                max_pages = linkedin_config.get("max_pages", 5)

                if keywords and location:
                    task_result = scrape_linkedin_jobs_task.delay(
                        keywords=keywords,
                        location=location,
                        max_jobs=max_jobs,
                        max_pages=max_pages,
                    )

                    source_results["linkedin"] = {
                        "task_id": task_result.id,
                        "status": "queued",
                        "keywords": keywords,
                        "location": location,
                    }

                    logger.info(f"LinkedIn scraping queued: {task_result.id}")
                else:
                    logger.warning("LinkedIn: Missing keywords or location")

            except Exception as e:
                logger.error(f"LinkedIn scraping setup failed: {e}")
                source_results["linkedin"] = {"status": "failed", "error": str(e)}

        if "naukri" in search_config:
            try:
                naukri_config = search_config["naukri"]
                keywords = naukri_config.get("keywords", "")
                location = naukri_config.get("location", "")
                max_jobs = naukri_config.get("max_jobs", 50)
                max_pages = naukri_config.get("max_pages", 5)

                if keywords and location:
                    # Queue Naukri scraping task
                    task_result = scrape_naukri_jobs_task.delay(
                        keywords=keywords,
                        location=location,
                        max_jobs=max_jobs,
                        max_pages=max_pages,
                    )

                    source_results["naukri"] = {
                        "task_id": task_result.id,
                        "status": "queued",
                        "keywords": keywords,
                        "location": location,
                    }

                    logger.info(f"Naukri scraping queued: {task_result.id}")
                else:
                    logger.warning("Naukri: Missing keywords or location")

            except Exception as e:
                logger.error(f"Naukri scraping setup failed: {e}")
                source_results["naukri"] = {"status": "failed", "error": str(e)}

        logger.info(f"Multi-source scraping task completed. Results: {source_results}")
        return {
            "status": "completed",
            "source_results": source_results,
            "message": "All scraping tasks have been queued successfully",
        }

    except Exception as exc:
        logger.error(f"Multi-source scraping task failed: {exc}")
        if self.request.retries < self.max_retries:
            countdown = 60 * (2**self.request.retries)
            raise self.retry(countdown=countdown, exc=exc)
        else:
            logger.error(
                f"Multi-source scraping task failed after {self.max_retries} retries"
            )
            raise


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def prune_old_jobs_task(self, days_old: int = 90):
    """
    Prune old jobs that have no interactions.

    Args:
        days_old: Remove jobs older than this many days (default: 90)
    """
    from django.utils import timezone
    from datetime import timedelta
    from job_aggregator.app.models import Job, SavedJob
    from job_aggregator.app.caches.redis_wrapper import RedisWrapper

    try:
        cutoff_date = timezone.now() - timedelta(days=days_old)
        old_jobs = Job.objects.filter(created_at__lt=cutoff_date)
        jobs_with_interactions = SavedJob.objects.values_list(
            "job_id", flat=True
        ).distinct()

        jobs_to_delete = old_jobs.exclude(id__in=jobs_with_interactions)
        jobs_count = jobs_to_delete.count()

        if jobs_count == 0:
            logger.info(f"No old jobs to prune (cutoff: {cutoff_date})")
            return {"deleted_count": 0, "message": "No jobs to prune"}

        job_ids_to_delete = list(jobs_to_delete.values_list("id", flat=True))
        jobs_to_delete.delete()

        cache_wrapper = RedisWrapper()

        job_search_handler = cache_wrapper.get_job_search_handler({})
        job_search_handler.invalidate_configuration()

        recent_jobs_handler = cache_wrapper.get_recent_jobs_handler()
        recent_jobs_handler.invalidate_configuration()

        job_stats_handler = cache_wrapper.get_job_stats_handler()
        job_stats_handler.invalidate_configuration()

        for job_id in job_ids_to_delete:
            job_detail_handler = cache_wrapper.get_job_detail_handler(str(job_id))
            job_detail_handler.invalidate_configuration()

        logger.info(
            f"Successfully pruned {jobs_count} old jobs (older than {days_old} days)"
        )

        return {
            "deleted_count": jobs_count,
            "cutoff_date": cutoff_date.isoformat(),
            "message": f"Pruned {jobs_count} old jobs",
        }

    except Exception as e:
        logger.error(f"Error pruning old jobs: {e}")
        raise self.retry(exc=e, countdown=60)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def cleanup_orphaned_saved_jobs_task(self):
    """
    Clean up saved job entries that reference deleted jobs.
    """
    from job_aggregator.app.models import SavedJob, Job

    try:
        orphaned_saved_jobs = SavedJob.objects.filter(job__isnull=True)

        orphaned_count = orphaned_saved_jobs.count()

        if orphaned_count == 0:
            logger.info("No orphaned saved jobs found")
            return {"deleted_count": 0, "message": "No orphaned saved jobs"}

        orphaned_saved_jobs.delete()

        logger.info(f"Cleaned up {orphaned_count} orphaned saved job entries")

        return {
            "deleted_count": orphaned_count,
            "message": f"Cleaned up {orphaned_count} orphaned saved jobs",
        }

    except Exception as e:
        logger.error(f"Error cleaning up orphaned saved jobs: {e}")
        raise self.retry(exc=e, countdown=60)
