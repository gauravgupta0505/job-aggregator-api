from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.core.cache import cache
from django.utils import timezone
import time
import logging
from rest_framework import status

from job_aggregator.app.schemas.pydantic.health import HealthCheckResponseModel, ServiceStatusModel
from job_aggregator.app.controllers.health_controller import HealthController

logger = logging.getLogger(__name__)


class HealthCheckView(APIView):
    """Health check endpoint with service dependencies."""
    permission_classes = [AllowAny]
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.controller = HealthController()
    
    def get(self, request):
        """Get system health status."""
        try:
            response_data = self.controller.get_health_status()

            return Response(response_data.model_dump())

        except Exception as e:
            logger.error(f"Error in health check: {e}")
            return Response(
                {
                    "status": "error",
                    "message": "Health check failed",
                    "timestamp": timezone.now().isoformat(),
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
