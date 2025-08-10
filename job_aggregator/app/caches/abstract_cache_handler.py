import logging
from abc import abstractmethod
from typing import Any, Optional

from job_aggregator.app.caches.base.base_handler import BaseCacheHandler


logger = logging.getLogger(__name__)


class ReadThroughCacheHandler(BaseCacheHandler):
    """Abstract read-through cache handler."""
    
    def get_configuration(self) -> Optional[Any]:
        """Get configuration with automatic fallback to source."""
        cached_content = self.redis_client.get(self.cache_key)
        if cached_content is not None:
            return cached_content
        
        try:
            fresh_content = self.fetch_from_source()
            if fresh_content is not None:
                self.set_configuration(fresh_content)
            return fresh_content
        except Exception as e:
            logger.error(f"Error fetching from source for key {self.cache_key}: {e}")
            return None
    
    @abstractmethod
    def fetch_from_source(self) -> Optional[Any]:
        """Fetch data from source (database, API, etc.)."""
        pass 