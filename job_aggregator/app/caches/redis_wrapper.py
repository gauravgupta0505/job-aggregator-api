"""
Simple Redis wrapper for views to create cache handlers.
"""

from typing import Dict, Any
from job_aggregator.app.caches.base.redis_client import RedisClient
from job_aggregator.app.caches.view_cache_handlers import (
    JobSearchCacheHandler,
    JobDetailCacheHandler,
    RecentJobsCacheHandler,
    JobStatsCacheHandler,
    SavedJobsCacheHandler,
    UserCacheHandler
)


class RedisWrapper:
    """Wrapper for Redis cache operations."""
    
    def __init__(self, connection_name: str = "default"):
        self.redis_client = RedisClient(connection_name=connection_name)
    
    def get_job_search_handler(self, search_params: Dict[str, Any]) -> JobSearchCacheHandler:
        """Get job search cache handler."""
        return JobSearchCacheHandler(
            redis_client=self.redis_client,
            search_params=search_params
        )
    
    def get_job_detail_handler(self, job_id: str) -> 'JobDetailCacheHandler':
        """Get job detail cache handler."""
        from job_aggregator.app.caches.view_cache_handlers import JobDetailCacheHandler
        return JobDetailCacheHandler(
            redis_client=self.redis_client,
            job_id=job_id
        )
    
    def get_recent_jobs_handler(self) -> RecentJobsCacheHandler:
        """Get recent jobs cache handler."""
        return RecentJobsCacheHandler(redis_client=self.redis_client)
    
    def get_job_stats_handler(self) -> JobStatsCacheHandler:
        """Get job statistics cache handler."""
        return JobStatsCacheHandler(redis_client=self.redis_client)
    
    def get_saved_jobs_handler(self, user_id: str, filters: Dict[str, Any]) -> SavedJobsCacheHandler:
        """Get saved jobs cache handler."""
        return SavedJobsCacheHandler(
            redis_client=self.redis_client,
            user_id=user_id,
            filters=filters
        )
    
    def get_user_handler(self, user_id: str) -> UserCacheHandler:
        """Get user cache handler."""
        return UserCacheHandler(
            redis_client=self.redis_client,
            user_id=user_id
        ) 