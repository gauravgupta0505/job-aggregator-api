from typing import Optional, Dict, Any, List
from django.core.paginator import Paginator
from django.utils import timezone
import logging

from job_aggregator.app.models import ExportJob
from job_aggregator.app.schemas.pydantic.exports import (
    ExportRequestModel,
    ExportJobResponseModel,
    ExportCreateResponseModel,
    ExportListResponseModel,
)
from job_aggregator.app.exceptions import ValidationError, ExportJobNotFoundError
from job_aggregator.app.tasks import export_jobs_task
from job_aggregator.app.caches.redis_wrapper import RedisWrapper

logger = logging.getLogger(__name__)


class ExportsController:
    """Controller for export-related operations."""

    def __init__(self):
        self.redis_wrapper = RedisWrapper()

    def create_export_job(
        self, user_id: str, request_data: ExportRequestModel
    ) -> ExportCreateResponseModel:
        """Create a new export job and queue it for processing."""
        logger.info("GOING AT IT!")
        logger.info(f"export_jobs_task type: {type(export_jobs_task)}")
        logger.info(f"export_jobs_task name: {export_jobs_task.name}")
        try:
            export_job = ExportJob.objects.create(
                user_id=user_id,
                filters=(
                    request_data.filters.model_dump() if request_data.filters else {}
                ),
                status="pending",
            )

            logger.info(f"Queuing export task for job {export_job.id}")
            try:
                logger.info("Testing direct task call...")
                result = export_jobs_task.apply_async(args=[str(export_job.id)])
                logger.info(f"Direct task call result: {result}")

                task_result = export_jobs_task.delay(str(export_job.id))
                logger.info(
                    f"Export task queued successfully for job {export_job.id}, task_id: {task_result.id}"
                )
            except Exception as task_error:
                logger.error(f"Failed to queue export task: {task_error}")
                import traceback

                logger.error(f"Task error traceback: {traceback.format_exc()}")
                raise
            logger.info(f"Export job {export_job.id} queued for user {user_id}")

            return ExportCreateResponseModel(
                export_id=str(export_job.id),
                status="processing",
                estimated_completion=None,
                message="Export job created and queued for processing",
            )

        except Exception as e:
            logger.error(f"Error creating export job: {e}")
            raise ValidationError(f"Failed to create export job: {e}")

    def get_export_job(self, export_id: str, user_id: str) -> ExportJobResponseModel:
        """Get export job details."""
        try:
            export_job = ExportJob.objects.get(id=export_id, user_id=user_id)
            return ExportJobResponseModel.model_validate(export_job)

        except ExportJob.DoesNotExist:
            raise ExportJobNotFoundError(f"Export job with ID {export_id} not found")
        except Exception as e:
            logger.error(f"Error getting export job: {e}")
            raise ValidationError(f"Failed to get export job: {e}")

    def get_user_exports(
        self, user_id: str, page: int = 1, limit: int = 20
    ) -> ExportListResponseModel:
        """Get paginated list of user's export jobs."""
        try:
            queryset = ExportJob.objects.filter(user_id=user_id).order_by("-created_at")

            paginator = Paginator(queryset, limit)
            page_obj = paginator.get_page(page)
            exports = [
                ExportJobResponseModel.model_validate(export) for export in page_obj
            ]

            response = ExportListResponseModel(
                exports=exports,
                total=paginator.count,
                page=page_obj.number,
                limit=limit,
                total_pages=paginator.num_pages,
                has_next=page_obj.has_next(),
                has_previous=page_obj.has_previous(),
            )

            return response

        except Exception as e:
            logger.error(f"Error getting user exports: {e}")
            raise ValidationError(f"Failed to get user exports: {e}")

    def update_export_status(
        self, export_id: str, status: str, **kwargs
    ) -> ExportJobResponseModel:
        """Update export job status (typically called by background tasks)."""
        try:
            export_job = ExportJob.objects.get(id=export_id)
            export_job.status = status

            if "file_url" in kwargs:
                export_job.file_url = kwargs["file_url"]
            if "error_message" in kwargs:
                export_job.error_message = kwargs["error_message"]
            if status in ["completed", "failed"]:
                export_job.completed_at = timezone.now()

            export_job.save()

            return ExportJobResponseModel.model_validate(export_job)

        except ExportJob.DoesNotExist:
            raise ExportJobNotFoundError(f"Export job with ID {export_id} not found")
        except Exception as e:
            logger.error(f"Error updating export job status: {e}")
            raise ValidationError(f"Failed to update export job status: {e}")

    def delete_export_job(self, export_id: str, user_id: str) -> bool:
        """Delete an export job."""
        try:
            export_job = ExportJob.objects.get(id=export_id, user_id=user_id)
            export_job.delete()
            return True

        except ExportJob.DoesNotExist:
            raise ExportJobNotFoundError(f"Export job with ID {export_id} not found")
        except Exception as e:
            logger.error(f"Error deleting export job: {e}")
            raise ValidationError(f"Failed to delete export job: {e}")

    def get_export_job_by_id(self, export_id: str, user_id: str) -> ExportJob:
        """Get ExportJob model instance by ID and user."""
        try:
            return ExportJob.objects.get(id=export_id, user_id=user_id)
        except ExportJob.DoesNotExist:
            raise ExportJobNotFoundError(f"Export job with ID {export_id} not found")

    def cleanup_old_exports(self, days_old: int = 30) -> int:
        """Clean up old completed export jobs."""
        try:
            cutoff_date = timezone.now() - timezone.timedelta(days=days_old)
            old_exports = ExportJob.objects.filter(
                status__in=["completed", "failed"], created_at__lt=cutoff_date
            )

            count = old_exports.count()
            old_exports.delete()

            logger.info(f"Cleaned up {count} old export jobs")
            return count

        except Exception as e:
            logger.error(f"Error cleaning up old exports: {e}")
            raise ValidationError(f"Failed to cleanup old exports: {e}")
