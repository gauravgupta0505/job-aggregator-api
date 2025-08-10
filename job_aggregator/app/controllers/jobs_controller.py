from typing import Optional, Dict, Any, List
from django.core.paginator import Paginator
from django.db.models import Q, Count, Avg
from django.utils import timezone
from datetime import timedelta
import logging

from job_aggregator.app.models import Job, SavedJob
from job_aggregator.app.schemas.pydantic.jobs import (
    JobSearchRequestModel,
    JobListResponseModel,
    JobResponseModel,
    JobDetailResponseModel,
    SaveJobRequestModel,
    SaveJobResponseModel,
    JobStatsResponseModel,
    RecentJobsResponseModel,
)
from job_aggregator.app.exceptions import JobNotFoundError, JobAlreadySavedError, ValidationError
from job_aggregator.app.caches.redis_wrapper import RedisWrapper

logger = logging.getLogger(__name__)


class JobsController:
    """Controller for job-related operations."""
    
    def __init__(self):
        self.redis_wrapper = RedisWrapper()
    
    def search_jobs(self, search_params: JobSearchRequestModel) -> JobListResponseModel:
        """Search jobs with filters and pagination."""
        try:
            cache_handler = self.redis_wrapper.get_job_search_handler(search_params.model_dump())
            cached_result = cache_handler.get_configuration()
            
            if cached_result:
                return JobListResponseModel.model_validate(cached_result)
            
            queryset = Job.objects.all()
            
            if search_params.keywords:
                queryset = queryset.filter(
                    Q(title__icontains=search_params.keywords) |
                    Q(description__icontains=search_params.keywords) |
                    Q(company__icontains=search_params.keywords)
                )
            
            if search_params.location:
                queryset = queryset.filter(location__icontains=search_params.location)
            
            if search_params.job_type:
                queryset = queryset.filter(job_type=search_params.job_type)
            
            if search_params.company:
                queryset = queryset.filter(company__icontains=search_params.company)
            
            # Order by most recent
            queryset = queryset.order_by('-created_at')
            
            # Pagination
            paginator = Paginator(queryset, search_params.limit)
            page_obj = paginator.get_page(search_params.page)
            
            # Convert to response models
            jobs = [JobResponseModel.model_validate(job) for job in page_obj]
            
            response = JobListResponseModel(
                jobs=jobs,
                total=paginator.count,
                page=page_obj.number,
                limit=search_params.limit,
                total_pages=paginator.num_pages,
                has_next=page_obj.has_next(),
                has_previous=page_obj.has_previous()
            )
            
            return response
            
        except Exception as e:
            logger.error(f"Error searching jobs: {e}")
            raise ValidationError(f"Failed to search jobs: {e}")
    
    def get_job_detail(self, job_id: str) -> JobDetailResponseModel:
        """Get detailed job information."""
        try:
            # Use cache handler for job details
            cache_handler = self.redis_wrapper.get_job_detail_handler(job_id)
            cached_result = cache_handler.get_configuration()
            
            if cached_result:
                return JobDetailResponseModel.model_validate(cached_result)
            
            # If cache miss, fetch from database
            job = Job.objects.get(id=job_id)
            return JobDetailResponseModel.model_validate(job)
            
        except Job.DoesNotExist:
            raise JobNotFoundError(f"Job with ID {job_id} not found")
        except Exception as e:
            logger.error(f"Error getting job detail: {e}")
            raise ValidationError(f"Failed to get job detail: {e}")
    
    def save_job(self, user_id: str, request_data: SaveJobRequestModel) -> SaveJobResponseModel:
        """Save a job for a user."""
        try:
            job = Job.objects.get(id=request_data.job_id)
            
            saved_job, created = SavedJob.objects.get_or_create(
                user_id=user_id,
                job=job,
                defaults={'notes': request_data.notes}
            )
            
            if not created and request_data.notes:
                saved_job.notes = request_data.notes
                saved_job.save()
            
            cache_handler = self.redis_wrapper.get_saved_jobs_handler(user_id, {})
            cache_handler.invalidate_configuration()
            
            return SaveJobResponseModel(
                message="Job saved successfully",
                saved_job_id=str(saved_job.id),
                created=created,
                job_title=job.title,
                company=job.company
            )
            
        except Job.DoesNotExist:
            raise JobNotFoundError(f"Job with ID {request_data.job_id} not found")
        except Exception as e:
            logger.error(f"Error saving job: {e}")
            raise ValidationError(f"Failed to save job: {e}")
    
    def get_recent_jobs(self, days: int = 7) -> RecentJobsResponseModel:
        """Get recent jobs from the last N days."""
        try:
            cache_handler = self.redis_wrapper.get_recent_jobs_handler()
            cached_result = cache_handler.get_configuration()
            
            if cached_result:
                return RecentJobsResponseModel.model_validate(cached_result)
            
            # If cache miss, fetch from database
            cutoff_date = timezone.now() - timedelta(days=days)
            recent_jobs = Job.objects.filter(
                created_at__gte=cutoff_date
            ).order_by('-created_at')[:50]  # Limit to 50 recent jobs
            
            jobs = [JobResponseModel.model_validate(job) for job in recent_jobs]
            
            response = RecentJobsResponseModel(
                jobs=jobs,
                total=len(jobs),
                cutoff_date=cutoff_date
            )
            
            return response
            
        except Exception as e:
            logger.error(f"Error getting recent jobs: {e}")
            raise ValidationError(f"Failed to get recent jobs: {e}")
    
    def get_job_stats(self) -> JobStatsResponseModel:
        """Get job statistics."""
        try:
            # Use cache handler for job stats
            cache_handler = self.redis_wrapper.get_job_stats_handler()
            cached_result = cache_handler.get_configuration()
            
            if cached_result:
                return JobStatsResponseModel.model_validate(cached_result)
            
            total_jobs = Job.objects.count()
            
            jobs_by_source = dict(
                Job.objects.values('source').annotate(count=Count('id')).values_list('source', 'count')
            )
            
            jobs_by_type = dict(
                Job.objects.values('job_type').annotate(count=Count('id')).values_list('job_type', 'count')
            )
            
            jobs_by_location = dict(
                Job.objects.values('location').annotate(count=Count('id'))
                .order_by('-count')[:10].values_list('location', 'count')
            )
            
            cutoff_date = timezone.now() - timedelta(days=7)
            recent_jobs_count = Job.objects.filter(created_at__gte=cutoff_date).count()
            
            salary_stats = Job.objects.filter(
                salary_min__isnull=False,
                salary_max__isnull=False
            ).aggregate(
                avg_min=Avg('salary_min'),
                avg_max=Avg('salary_max')
            )
            
            average_salary = None
            if salary_stats['avg_min'] and salary_stats['avg_max']:
                average_salary = (salary_stats['avg_min'] + salary_stats['avg_max']) / 2
            
            stats = JobStatsResponseModel(
                total_jobs=total_jobs,
                jobs_by_source=jobs_by_source,
                jobs_by_type=jobs_by_type,
                jobs_by_location=jobs_by_location,
                recent_jobs_count=recent_jobs_count,
                average_salary=average_salary,
                last_updated=timezone.now()
            )
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting job stats: {e}")
            raise ValidationError(f"Failed to get job stats: {e}") 