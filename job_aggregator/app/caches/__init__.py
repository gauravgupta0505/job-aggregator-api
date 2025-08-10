"""
Cache handlers for Job Aggregator API.
Provides simple and flexible caching with Redis.
"""

from .abstract_cache_handler import ReadThroughCacheHandler
from .example_handlers import (
    UserCacheHandler,
    JobCacheHandler,
    JobSearchCacheHandler,
    UserSavedJobsCacheHandler,
    JobStatsCacheHandler,
    SearchSuggestionsCacheHandler,
    JobApplicationCacheHandler,
    CompanyCacheHandler,
    UserJobInteractionCacheHandler,
    UserPreferencesCacheHandler,
    JobRecommendationsCacheHandler,
)
from .view_cache_handlers import (
    JobSearchCacheHandler as ViewJobSearchCacheHandler,
    RecentJobsCacheHandler,
    JobStatsCacheHandler as ViewJobStatsCacheHandler,
    SavedJobsCacheHandler,
)
from .redis_wrapper import RedisWrapper

__all__ = [
    'RedisClient',
    'BaseCacheHandler',
    'ReadThroughCacheHandler',
    'RedisWrapper',
    # Example handlers
    'UserCacheHandler',
    'JobCacheHandler',
    'JobSearchCacheHandler',
    'UserSavedJobsCacheHandler',
    'JobStatsCacheHandler',
    'SearchSuggestionsCacheHandler',
    'JobApplicationCacheHandler',
    'CompanyCacheHandler',
    'UserJobInteractionCacheHandler',
    'UserPreferencesCacheHandler',
    'JobRecommendationsCacheHandler',
    # View handlers
    'ViewJobSearchCacheHandler',
    'RecentJobsCacheHandler',
    'ViewJobStatsCacheHandler',
    'SavedJobsCacheHandler',
    'JobDetailCacheHandler',
    'UserProfileCacheHandler',
] 