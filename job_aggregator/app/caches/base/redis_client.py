"""
Simple Redis client for Job Aggregator API.
Provides basic get, set, and invalidate operations.
"""

import logging
import json
from typing import Any, Optional
from django_redis import get_redis_connection

logger = logging.getLogger(__name__)


class RedisClient:
    """
    Simple Redis client with basic caching operations.
    """

    def __init__(self, connection_name: str = "default", key_prefix: str = "job_aggregator"):
        """
        Initialize Redis client.
        
        Args:
            connection_name: Redis connection name from settings
            key_prefix: Prefix for all cache keys
        """
        self.connection_name = connection_name
        self.key_prefix = key_prefix
        self._redis_client = None

    @property
    def redis_client(self):
        """Get Redis client connection."""
        if self._redis_client is None:
            try:
                self._redis_client = get_redis_connection(self.connection_name)
            except Exception as e:
                logger.error(f"Failed to get Redis connection: {e}")
                raise
        return self._redis_client

    def get(self, key: str) -> Optional[Any]:
        """
        Get value from Redis cache.
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found
        """
        try:
            full_key = f"{self.key_prefix}:{key}"
            value = self.redis_client.get(full_key)
            
            if value is None:
                return None
            
            # Deserialize the value
            return self._deserialize_value(value.decode('utf-8'))
            
        except Exception as e:
            logger.error(f"Error getting value from Redis for key {key}: {e}")
            return None

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """
        Set value in Redis cache.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time-to-live in seconds (optional)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            full_key = f"{self.key_prefix}:{key}"
            
            # Serialize the value
            serialized_value = self._serialize_value(value)
            
            # Set in Redis with TTL
            if ttl is not None:
                result = self.redis_client.setex(full_key, ttl, serialized_value)
            else:
                result = self.redis_client.set(full_key, serialized_value)
            
            logger.debug(f"Successfully cached value for key: {key} with TTL: {ttl}s")
            return bool(result)
            
        except Exception as e:
            logger.error(f"Error setting value in Redis for key {key}: {e}")
            return False

    def invalidate(self, key: str) -> bool:
        """
        Delete value from Redis cache.
        
        Args:
            key: Cache key
            
        Returns:
            True if successful, False otherwise
        """
        try:
            full_key = f"{self.key_prefix}:{key}"
            result = self.redis_client.delete(full_key)
            
            logger.debug(f"Successfully invalidated key: {key}")
            return bool(result)
            
        except Exception as e:
            logger.error(f"Error invalidating key {key} from Redis: {e}")
            return False

    def _serialize_value(self, value: Any) -> str:
        """Serialize value for caching."""
        try:
            return json.dumps(value, default=str)
        except (TypeError, ValueError) as e:
            logger.warning(f"Failed to serialize value: {e}")
            return str(value)

    def _deserialize_value(self, serialized_value: str) -> Any:
        """Deserialize value from cache."""
        try:
            return json.loads(serialized_value)
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning(f"Failed to deserialize value: {e}")
            return serialized_value 