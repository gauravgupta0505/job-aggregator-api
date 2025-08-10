"""
Abstract cache handler for Job Aggregator API.
Provides flexible caching with declarative key patterns and timeouts.
"""

import logging
from abc import ABC
from typing import Optional, Any

from job_aggregator.app.caches.base.redis_client import RedisClient

logger = logging.getLogger(__name__)


class BaseCacheHandler(ABC):
    """Base cache handler with common functionality."""

    KEY: str = None
    TIMEOUT: int = None

    def __init__(self, redis_client: RedisClient, **kwargs):
        if self.KEY is None or self.TIMEOUT is None:
            raise ValueError(
                f"KEY and TIMEOUT must be defined for {self.__class__.__name__}"
            )

        self.redis_client = redis_client
        self.cache_key = self._generate_key(**kwargs)

    def _generate_key(self, **kwargs) -> str:
        """
        Generate cache key based on the KEY pattern and provided arguments.
        This is called once during initialization.

        Args:
            **kwargs: Variables to format the key pattern

        Returns:
            Generated cache key
        """
        key = self.KEY

        # Replace keyword arguments in the key pattern
        for key_name, value in kwargs.items():
            key = key.replace(f"{{{key_name}}}", str(value))

        return key

    def get_configuration(self) -> Optional[Any]:
        """Get configuration from cache."""
        return self.redis_client.get(self.cache_key)

    def set_configuration(self, value: Any) -> bool:
        """Set configuration in cache."""
        return self.redis_client.set(self.cache_key, value, self.TIMEOUT)

    def invalidate_configuration(self) -> bool:
        """Invalidate configuration in cache."""
        return self.redis_client.invalidate(self.cache_key)
