from rest_framework import status
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView
import logging

from job_aggregator.app.exceptions import ValidationError, JobNotFoundError
from job_aggregator.app.controllers.jobs_controller import JobsController
from job_aggregator.app.schemas.pydantic.jobs import (
    JobSearchRequestModel,
    JobResponseModel,
    JobDetailResponseModel,
    JobStatsResponseModel,
    RecentJobsResponseModel,
)

logger = logging.getLogger(__name__)


class JobSearchView(APIView):
    """Job search with caching and performance optimizations."""

    permission_classes = [AllowAny]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.controller = JobsController()

    def get(self, request):
        """Get filtered jobs based on search parameters."""
        try:
            search_params = JobSearchRequestModel.model_validate(request.query_params)

            response_data = self.controller.search_jobs(search_params)

            return Response(response_data.model_dump())

        except ValidationError as e:
            logger.error(f"Validation error in job search: {e}")
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error in job search: {e}")
            return Response(
                {"error": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class JobDetailView(APIView):
    """Get job details by ID."""

    permission_classes = [AllowAny]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.controller = JobsController()

    def get(self, request, id):
        """Get job with proper error handling."""
        try:
            job_detail = self.controller.get_job_detail(id)

            return Response(job_detail.model_dump())

        except JobNotFoundError as e:
            logger.error(f"Job not found: {e}")
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"Error getting job detail: {e}")
            return Response(
                {"error": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class RecentJobsView(APIView):
    """Get recent jobs."""

    permission_classes = [AllowAny]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.controller = JobsController()

    def get(self, request):
        """Get recent jobs with caching."""
        try:
            response_data = self.controller.get_recent_jobs()

            return Response(response_data.model_dump())

        except ValidationError as e:
            logger.error(f"Validation error in recent jobs: {e}")
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error in recent jobs: {e}")
            return Response(
                {"error": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class JobStatsView(APIView):
    """Get job statistics."""

    permission_classes = [AllowAny]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.controller = JobsController()

    def get(self, request):
        """Get job statistics."""
        try:
            stats = self.controller.get_job_stats()

            return Response(stats.model_dump())

        except ValidationError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error in job stats: {e}")
            return Response(
                {"error": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
