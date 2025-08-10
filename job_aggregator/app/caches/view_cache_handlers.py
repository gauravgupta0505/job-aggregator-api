"""
Cache handlers for views using ReadThroughCacheHandler.
Minimal implementation with only fetch_from_source method.
"""

from typing import Optional, List, Dict, Any
from django.core.paginator import Paginator
from django.db.models import Q, Count, Avg
from django.utils import timezone
from datetime import timedelta
import logging

from job_aggregator.app.models import Job, SavedJob, User
from job_aggregator.app.schemas.pydantic.jobs import (
    JobSearchRequestModel,
    JobListResponseModel,
    JobResponseModel,
)
from job_aggregator.app.schemas.pydantic.saved_jobs import (
    SavedJobListResponseModel,
    SavedJobResponseModel,
)
from job_aggregator.app.schemas.pydantic.users import UserProfileResponseModel
from job_aggregator.app.caches.abstract_cache_handler import ReadThroughCacheHandler
from job_aggregator.app.schemas.pydantic.jobs import RecentJobsResponseModel

logger = logging.getLogger(__name__)


class JobSearchCacheHandler(ReadThroughCacheHandler):
    """Cache handler for job search results."""

    KEY = "job_search"
    TIMEOUT = 900  # 15 minutes

    def fetch_from_source(self) -> Optional[Dict[str, Any]]:
        try:
            # Parse search parameters from cache key
            search_params = self.search_params

            # Build queryset
            queryset = Job.objects.all()

            if search_params.get("keywords"):
                keywords = search_params["keywords"]
                queryset = queryset.filter(
                    Q(title__icontains=keywords)
                    | Q(description__icontains=keywords)
                    | Q(company__icontains=keywords)
                )

            if search_params.get("location"):
                location = search_params["location"]
                queryset = queryset.filter(location__icontains=location)

            if search_params.get("job_type"):
                queryset = queryset.filter(job_type=search_params["job_type"])

            if search_params.get("experience_level"):
                queryset = queryset.filter(
                    experience_level=search_params["experience_level"]
                )

            if search_params.get("company"):
                queryset = queryset.filter(company__icontains=search_params["company"])

            # Pagination
            page = search_params.get("page", 1)
            limit = search_params.get("limit", 20)
            paginator = Paginator(queryset, limit)
            page_obj = paginator.get_page(page)

            # Convert to Pydantic models
            jobs = [JobResponseModel.model_validate(job) for job in page_obj]

            response = JobListResponseModel(
                jobs=jobs,
                total=paginator.count,
                page=page_obj.number,
                limit=limit,
                total_pages=paginator.num_pages,
                has_next=page_obj.has_next(),
                has_previous=page_obj.has_previous(),
            )

            return response.model_dump()

        except Exception as e:
            logger.error(f"Error fetching job search results: {e}")
            return None


class JobDetailCacheHandler(ReadThroughCacheHandler):
    """Cache handler for job details."""

    KEY = "job_detail:{job_id}"
    TIMEOUT = 1800  # 30 minutes

    def fetch_from_source(self) -> Optional[Dict[str, Any]]:
        try:
            # Get job ID from cache key
            job_id = self.job_id

            # Fetch job from database
            job = Job.objects.get(id=job_id)
            
            # Convert to Pydantic model
            from job_aggregator.app.schemas.pydantic.jobs import JobDetailResponseModel
            response = JobDetailResponseModel.model_validate(job)
            
            return response.model_dump()

        except Job.DoesNotExist:
            logger.warning(f"Job {self.job_id} not found")
            return None
        except Exception as e:
            logger.error(f"Error fetching job detail: {e}")
            return None


class RecentJobsCacheHandler(ReadThroughCacheHandler):
    """Cache handler for recent jobs."""

    KEY = "recent_jobs"
    TIMEOUT = 600  # 10 minutes

    def fetch_from_source(self) -> Optional[Dict[str, Any]]:
        try:
            # Get recent jobs (last 7 days)
            cutoff_date = timezone.now() - timedelta(days=7)
            recent_jobs = Job.objects.filter(created_at__gte=cutoff_date).order_by(
                "-created_at"
            )[:50]

            # Convert to Pydantic models
            jobs = [JobResponseModel.model_validate(job) for job in recent_jobs]

            response = RecentJobsResponseModel(
                jobs=jobs,
                total=len(jobs),
                cutoff_date=cutoff_date
            )

            return response.model_dump()

        except Exception as e:
            logger.error(f"Error fetching recent jobs: {e}")
            return None


class JobStatsCacheHandler(ReadThroughCacheHandler):
    """Cache handler for job statistics."""

    KEY = "job_stats"
    TIMEOUT = 1800  # 30 minutes

    def fetch_from_source(self) -> Optional[Dict[str, Any]]:
        try:
            # Calculate statistics
            total_jobs = Job.objects.count()
            
            # Jobs by type
            jobs_by_type = dict(
                Job.objects.values('job_type').annotate(count=Count('id')).values_list('job_type', 'count')
            )
            
            # Jobs by source
            jobs_by_source = dict(
                Job.objects.values('source').annotate(count=Count('id')).values_list('source', 'count')
            )
            
            # Top locations
            jobs_by_location = dict(
                Job.objects.values('location').annotate(count=Count('id'))
                .order_by('-count')[:10].values_list('location', 'count')
            )
            
            # Recent jobs count
            cutoff_date = timezone.now() - timedelta(days=7)
            recent_jobs_count = Job.objects.filter(created_at__gte=cutoff_date).count()
            
            # Average salary (if available)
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

            stats = {
                "total_jobs": total_jobs,
                "jobs_by_source": jobs_by_source,
                "jobs_by_type": jobs_by_type,
                "jobs_by_location": jobs_by_location,
                "recent_jobs_count": recent_jobs_count,
                "average_salary": average_salary,
                "last_updated": timezone.now(),
            }

            return stats

        except Exception as e:
            logger.error(f"Error fetching job statistics: {e}")
            return None


class SavedJobsCacheHandler(ReadThroughCacheHandler):
    """Cache handler for saved jobs."""

    KEY = "saved_jobs"
    TIMEOUT = 1200  # 20 minutes

    def fetch_from_source(self) -> Optional[Dict[str, Any]]:
        try:
            user_id = self.user_id
            filters = self.filters

            queryset = SavedJob.objects.filter(user_id=user_id).select_related("job")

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

            # Pagination
            page = filters.get("page", 1)
            limit = filters.get("limit", 20)
            paginator = Paginator(queryset, limit)
            page_obj = paginator.get_page(page)

            # Convert to Pydantic models
            saved_jobs = [
                SavedJobResponseModel.model_validate(saved_job)
                for saved_job in page_obj
            ]

            response = SavedJobListResponseModel(
                saved_jobs=saved_jobs,
                total=paginator.count,
                page=page_obj.number,
                limit=limit,
                total_pages=paginator.num_pages,
                has_next=page_obj.has_next(),
                has_previous=page_obj.has_previous(),
            )

            return response.model_dump()

        except Exception as e:
            logger.error(f"Error fetching saved jobs: {e}")
            return None


class UserCacheHandler(ReadThroughCacheHandler):
    """Cache handler for user information."""

    KEY = "user"
    TIMEOUT = 3600  # 1 hour

    def fetch_from_source(self) -> Optional[Dict[str, Any]]:
        try:
            user_id = self.user_id
            user = User.objects.get(id=user_id)

            # Convert to Pydantic model
            user_response = UserProfileResponseModel.model_validate(user)
            return user_response.model_dump()

        except User.DoesNotExist:
            logger.error(f"User with ID {user_id} not found")
            return None
        except Exception as e:
            logger.error(f"Error fetching user information: {e}")
            return None
