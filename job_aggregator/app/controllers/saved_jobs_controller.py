from typing import Optional, List, Dict, Any
from django.db import transaction
from django.core.exceptions import ObjectDoesNotExist
from django.core.paginator import Paginator
from django.utils import timezone
import logging

from job_aggregator.app.models import Job, SavedJob
from job_aggregator.app.schemas.pydantic.saved_jobs import (
    SavedJobRequestModel,
    SavedJobFiltersModel,
    SavedJobResponseModel,
    SavedJobListResponseModel,
    UpdateSavedJobModel,
)
from job_aggregator.app.caches.redis_wrapper import RedisWrapper
from job_aggregator.app.exceptions import SavedJobNotFoundError, ValidationError

logger = logging.getLogger(__name__)


class SavedJobsController:
    """Controller for saved jobs business logic."""

    def __init__(self):
        self.redis_wrapper = RedisWrapper()

    def _build_saved_job_response(self, saved_job: SavedJob) -> SavedJobResponseModel:
        """Build SavedJobResponseModel from SavedJob with related Job data."""
        # Calculate salary range
        salary_range = None
        if saved_job.job.salary_min and saved_job.job.salary_max:
            salary_range = f"{saved_job.job.salary_min:,}-{saved_job.job.salary_max:,} {saved_job.job.salary_currency}"
        elif saved_job.job.salary_min:
            salary_range = (
                f"{saved_job.job.salary_min:,}+ {saved_job.job.salary_currency}"
            )
        elif saved_job.job.salary_max:
            salary_range = (
                f"Up to {saved_job.job.salary_max:,} {saved_job.job.salary_currency}"
            )

        return SavedJobResponseModel(
            id=str(saved_job.id),
            job_title=saved_job.job.title,
            company=saved_job.job.company,
            location=saved_job.job.location,
            salary_range=salary_range,
            job_url=saved_job.job.url,
            saved_date=saved_job.created_at,
            applied_date=saved_job.applied_at,
            notes=saved_job.notes,
            job_type=saved_job.job.job_type,
            experience_level=saved_job.job.experience_level,
        )

    def save_job(
        self, user_id: str, request_data: SavedJobRequestModel
    ) -> SavedJobResponseModel:
        try:
            job = Job.objects.get(id=request_data.job_id)

            existing_saved = SavedJob.objects.filter(user_id=user_id, job=job).first()

            if existing_saved:
                existing_saved.notes = request_data.notes or ""
                existing_saved.save()
                saved_job = existing_saved
            else:
                saved_job = SavedJob.objects.create(
                    user_id=user_id, job=job, notes=request_data.notes or ""
                )

            # Reload the saved job with related job data for proper serialization
            saved_job = SavedJob.objects.select_related("job").get(id=saved_job.id)

            self._invalidate_user_cache(user_id)

            return self._build_saved_job_response(saved_job)

        except Job.DoesNotExist:
            raise ValidationError(f"Job with ID {request_data.job_id} not found")
        except Exception as e:
            logger.error(f"Failed to save job: {e}")
            raise ValidationError(f"Failed to save job: {str(e)}")

    def get_saved_jobs(
        self, user_id: str, filters: SavedJobFiltersModel
    ) -> SavedJobListResponseModel:
        try:
            cache_handler = self.redis_wrapper.get_saved_jobs_handler(
                user_id=user_id, filters=filters.model_dump()
            )

            cached_result = cache_handler.get_configuration()
            if cached_result:
                return SavedJobListResponseModel.model_validate(cached_result)
            queryset = SavedJob.objects.filter(user_id=user_id).select_related("job")
            if filters.applied_only:
                queryset = queryset.filter(applied_at__isnull=False)
            if filters.date_from:
                queryset = queryset.filter(created_at__gte=filters.date_from)
            if filters.date_to:
                queryset = queryset.filter(created_at__lte=filters.date_to)
            if filters.job_type:
                queryset = queryset.filter(job__job_type=filters.job_type)
            if filters.company:
                queryset = queryset.filter(job__company__icontains=filters.company)
            paginator = Paginator(queryset, filters.limit)
            page_obj = paginator.get_page(filters.page)

            saved_jobs = [
                self._build_saved_job_response(saved_job) for saved_job in page_obj
            ]
            response = SavedJobListResponseModel(
                saved_jobs=saved_jobs,
                total=paginator.count,
                page=page_obj.number,
                limit=filters.limit,
                total_pages=paginator.num_pages,
                has_next=page_obj.has_next(),
                has_previous=page_obj.has_previous(),
            )

            cache_handler.set_configuration(response.model_dump())

            return response

        except Exception as e:
            logger.error(f"Failed to fetch saved jobs: {e}")
            raise ValidationError(f"Failed to fetch saved jobs: {str(e)}")

    def get_saved_job(self, user_id: str, saved_job_id: str) -> SavedJobResponseModel:
        """Get a specific saved job."""
        try:
            saved_job = SavedJob.objects.select_related("job").get(
                id=saved_job_id, user_id=user_id
            )
            return self._build_saved_job_response(saved_job)
        except SavedJob.DoesNotExist:
            raise SavedJobNotFoundError(f"Saved job with ID {saved_job_id} not found")

    def update_saved_job(
        self, user_id: str, saved_job_id: str, update_data: UpdateSavedJobModel
    ) -> SavedJobResponseModel:
        """Update a saved job."""
        try:
            with transaction.atomic():
                saved_job = SavedJob.objects.select_for_update().get(
                    id=saved_job_id, user_id=user_id
                )

                # Update fields
                if update_data.notes is not None:
                    saved_job.notes = update_data.notes
                if update_data.applied_at is not None:
                    saved_job.applied_at = update_data.applied_at

                saved_job.save()

                # Reload the saved job with related job data for proper serialization
                saved_job = SavedJob.objects.select_related("job").get(id=saved_job.id)

                # Invalidate cache
                self._invalidate_user_cache(user_id)

                return self._build_saved_job_response(saved_job)

        except SavedJob.DoesNotExist:
            raise SavedJobNotFoundError(f"Saved job with ID {saved_job_id} not found")
        except Exception as e:
            logger.error(f"Failed to update saved job: {e}")
            raise ValidationError(f"Failed to update saved job: {str(e)}")

    def delete_saved_job(self, user_id: str, saved_job_id: str) -> bool:
        """Delete a saved job."""
        try:
            saved_job = SavedJob.objects.get(id=saved_job_id, user_id=user_id)
            saved_job.delete()

            # Invalidate cache
            self._invalidate_user_cache(user_id)

            return True

        except SavedJob.DoesNotExist:
            raise SavedJobNotFoundError(f"Saved job with ID {saved_job_id} not found")
        except Exception as e:
            logger.error(f"Failed to delete saved job: {e}")
            raise ValidationError(f"Failed to delete saved job: {str(e)}")

    def mark_job_applied(
        self, user_id: str, saved_job_id: str
    ) -> SavedJobResponseModel:
        """Mark a saved job as applied."""
        logger.info("Marking job as applied")
        try:
            with transaction.atomic():
                saved_job = SavedJob.objects.select_for_update().get(
                    id=saved_job_id, user_id=user_id
                )

                saved_job.applied_at = timezone.now()
                saved_job.save()

                saved_job = SavedJob.objects.select_related("job").get(id=saved_job.id)

                self._invalidate_user_cache(user_id)

                return self._build_saved_job_response(saved_job)

        except SavedJob.DoesNotExist:
            raise SavedJobNotFoundError(f"Saved job with ID {saved_job_id} not found")
        except Exception as e:
            logger.error(f"Failed to mark job as applied: {e}")
            raise ValidationError(f"Failed to mark job as applied: {str(e)}")

    def _invalidate_user_cache(self, user_id: str):
        """Invalidate all caches related to a user."""
        try:
            cache_handler = self.redis_wrapper.get_saved_jobs_handler(
                user_id=user_id, filters={}
            )
            cache_handler.invalidate_configuration()
        except Exception as e:
            logger.warning(f"Cache invalidation failed: {e}")
