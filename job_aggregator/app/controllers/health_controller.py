from typing import Dict
from django.core.cache import cache
from django.utils import timezone
from django.db import connections
import time
import logging

from job_aggregator.app.schemas.pydantic.health import (
    HealthCheckResponseModel,
    ServiceStatusModel
)

logger = logging.getLogger(__name__)


class HealthController:
    """Controller for health check operations."""
    
    def check_health(self) -> HealthCheckResponseModel:
        """Check health of all services."""
        start_time = time.time()
        
        # Initialize services dict
        services = {}
        overall_status = 'healthy'
        
        try:
            from job_aggregator.app.models import Job
            Job.objects.count()
            services['database'] = ServiceStatusModel(status='healthy', error=None)
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            services['database'] = ServiceStatusModel(status='unhealthy', error=str(e))
            overall_status = 'degraded'
        
        try:
            cache.set('health_check', 'ok', 10)
            cache.get('health_check')
            services['cache'] = ServiceStatusModel(status='healthy', error=None)
        except Exception as e:
            logger.error(f"Cache health check failed: {e}")
            services['cache'] = ServiceStatusModel(status='unhealthy', error=str(e))
            overall_status = 'degraded'
        
        try:
            from celery import current_app
            current_app.control.inspect().active()
            services['celery'] = ServiceStatusModel(status='healthy', error=None)
        except Exception as e:
            logger.error(f"Celery health check failed: {e}")
            services['celery'] = ServiceStatusModel(status='unhealthy', error=str(e))
            overall_status = 'degraded'
        
        response_time = time.time() - start_time
        
        return HealthCheckResponseModel(
            status=overall_status,
            timestamp=timezone.now(),
            services=services,
            response_time=response_time
        ) 