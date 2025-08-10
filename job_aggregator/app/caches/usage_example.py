"""
Usage example for the simplified cache system.
Demonstrates how to use RedisClient and cache handlers with constructor variables.
"""

from job_aggregator.app.caches.base.redis_client import RedisClient
from job_aggregator.app.caches.example_handlers import (
    UserCacheHandler,
    JobCacheHandler,
    JobSearchCacheHandler,
    UserSavedJobsCacheHandler,
    UserJobInteractionCacheHandler,
)
from job_aggregator.app.caches.redis_wrapper import RedisWrapper


def example_usage():
    """Example of using the new cache system."""

    # Initialize wrapper
    cache_wrapper = RedisWrapper()

    # Get a specific cache handler
    search_params = {
        "keywords": "python developer",
        "location": "New York",
        "page": 1,
        "limit": 20,
    }

    job_search_handler = cache_wrapper.get_job_search_handler(search_params)

    # Get data (automatically handles cache miss)
    result = job_search_handler.get_configuration()

    if result:
        print("Data retrieved from cache or source")
        print(result)
    else:
        print("Failed to retrieve data")

    # Invalidate cache if needed
    job_search_handler.invalidate_configuration()


def example_with_database_fallback():
    """Example showing how to implement cache with database fallback."""

    redis_client = RedisClient()
    user_id = "user123"
    user_cache = UserCacheHandler(redis_client, user_id=user_id)

    def get_user_with_cache():
        """Get user with cache fallback to database."""

        # Try to get from cache first (user_id is already set in constructor)
        cached_user = user_cache.get_user()
        if cached_user:
            print(f"Cache hit for user {user_id}")
            return cached_user

        # Cache miss - fetch from database
        print(f"Cache miss for user {user_id}, fetching from database")
        user_data = fetch_user_from_database(user_id)  # Your database function

        if user_data:
            # Cache the result for next time
            user_cache.set_user(user_data)

        return user_data

    def fetch_user_from_database(user_id: str):
        """Mock database fetch function."""
        # This would be your actual database query
        return {"id": user_id, "name": "John Doe", "email": "john@example.com"}

    # Usage
    user = get_user_with_cache()
    print(f"User: {user}")


def example_multiple_handlers():
    """Example showing how to create multiple handlers for different use cases."""

    redis_client = RedisClient()
    user_id = "user123"
    job_id = "job456"

    # Create multiple handlers for the same user
    user_cache = UserCacheHandler(redis_client, user_id=user_id)
    saved_jobs_cache = UserSavedJobsCacheHandler(redis_client, user_id=user_id)

    # Create handlers for different jobs
    job1_cache = JobCacheHandler(redis_client, job_id="job1")
    job2_cache = JobCacheHandler(redis_client, job_id="job2")

    # Create interaction handlers for different types
    view_cache = UserJobInteractionCacheHandler(
        redis_client, user_id=user_id, job_id=job_id, interaction_type="view"
    )
    apply_cache = UserJobInteractionCacheHandler(
        redis_client, user_id=user_id, job_id=job_id, interaction_type="apply"
    )

    # Use them independently
    user_cache.set_user({"name": "John Doe"})
    job1_cache.set_job({"title": "Python Developer"})
    view_cache.set_interaction({"viewed_at": "2024-01-15"})

    print(f"User: {user_cache.get_user()}")
    print(f"Job1: {job1_cache.get_job()}")
    print(f"View interaction: {view_cache.get_interaction()}")


if __name__ == "__main__":
    print("=== Basic Cache Usage Example ===")
    example_usage()

    print("\n=== Cache with Database Fallback Example ===")
    example_with_database_fallback()

    print("\n=== Multiple Handlers Example ===")
    example_multiple_handlers()
