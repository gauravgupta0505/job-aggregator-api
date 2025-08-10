"""
Example cache handlers for Job Aggregator API.
Demonstrates how to create use-case specific cache handlers with declarative key patterns.
"""

from typing import Any, Dict, List
from job_aggregator.app.caches.base.base_handler import BaseCacheHandler


class UserCacheHandler(BaseCacheHandler):
    """
    Cache handler for user-related data.
    """
    KEY = "user:{user_id}"
    TIMEOUT = 60 * 60  # 1 hour

    def __init__(self, redis_client, user_id: str):
        super().__init__(redis_client, user_id=user_id)

    def get_user(self) -> Any:
        """Get user from cache."""
        return self.get_configuration()

    def set_user(self, user_data: Dict[str, Any]) -> bool:
        """Set user in cache."""
        return self.set_configuration(user_data)

    def invalidate_user(self) -> bool:
        """Invalidate user cache."""
        return self.invalidate_configuration()


class JobCacheHandler(BaseCacheHandler):
    """
    Cache handler for job-related data.
    """
    KEY = "job:{job_id}"
    TIMEOUT = 30 * 60  # 30 minutes

    def __init__(self, redis_client, job_id: str):
        super().__init__(redis_client, job_id=job_id)

    def get_job(self) -> Any:
        """Get job from cache."""
        return self.get_configuration()

    def set_job(self, job_data: Dict[str, Any]) -> bool:
        """Set job in cache."""
        return self.set_configuration(job_data)

    def invalidate_job(self) -> bool:
        """Invalidate job cache."""
        return self.invalidate_configuration()


class JobSearchCacheHandler(BaseCacheHandler):
    """
    Cache handler for job search results.
    """
    KEY = "job_search:{keywords}:{location}:{page}"
    TIMEOUT = 15 * 60  # 15 minutes

    def __init__(self, redis_client, keywords: str, location: str, page: int = 1):
        super().__init__(redis_client, keywords=keywords, location=location, page=page)

    def get_search_results(self) -> Any:
        """Get search results from cache."""
        return self.get_configuration()

    def set_search_results(self, results: List[Dict[str, Any]]) -> bool:
        """Set search results in cache."""
        return self.set_configuration(results)

    def invalidate_search_results(self) -> bool:
        """Invalidate search results cache."""
        return self.invalidate_configuration()


class UserSavedJobsCacheHandler(BaseCacheHandler):
    """
    Cache handler for user's saved jobs.
    """
    KEY = "user_saved_jobs:{user_id}"
    TIMEOUT = 2 * 60 * 60  # 2 hours

    def __init__(self, redis_client, user_id: str):
        super().__init__(redis_client, user_id=user_id)

    def get_saved_jobs(self) -> Any:
        """Get user's saved jobs from cache."""
        return self.get_configuration()

    def set_saved_jobs(self, saved_jobs: List[Dict[str, Any]]) -> bool:
        """Set user's saved jobs in cache."""
        return self.set_configuration(saved_jobs)

    def invalidate_saved_jobs(self) -> bool:
        """Invalidate user's saved jobs cache."""
        return self.invalidate_configuration()


class JobStatsCacheHandler(BaseCacheHandler):
    """
    Cache handler for job statistics.
    """
    KEY = "job_stats:{stats_type}"
    TIMEOUT = 60 * 60  # 1 hour

    def __init__(self, redis_client, stats_type: str = "general"):
        super().__init__(redis_client, stats_type=stats_type)

    def get_stats(self) -> Any:
        """Get job statistics from cache."""
        return self.get_configuration()

    def set_stats(self, stats_data: Dict[str, Any]) -> bool:
        """Set job statistics in cache."""
        return self.set_configuration(stats_data)

    def invalidate_stats(self) -> bool:
        """Invalidate job statistics cache."""
        return self.invalidate_configuration()


class SearchSuggestionsCacheHandler(BaseCacheHandler):
    """
    Cache handler for search suggestions.
    """
    KEY = "search_suggestions:{query}"
    TIMEOUT = 4 * 60 * 60  # 4 hours

    def __init__(self, redis_client, query: str):
        super().__init__(redis_client, query=query.lower())

    def get_suggestions(self) -> Any:
        """Get search suggestions from cache."""
        return self.get_configuration()

    def set_suggestions(self, suggestions: List[str]) -> bool:
        """Set search suggestions in cache."""
        return self.set_configuration(suggestions)

    def invalidate_suggestions(self) -> bool:
        """Invalidate search suggestions cache."""
        return self.invalidate_configuration()


class JobApplicationCacheHandler(BaseCacheHandler):
    """
    Cache handler for job applications.
    """
    KEY = "job_application:{user_id}:{job_id}"
    TIMEOUT = 24 * 60 * 60  # 24 hours

    def __init__(self, redis_client, user_id: str, job_id: str):
        super().__init__(redis_client, user_id=user_id, job_id=job_id)

    def get_application(self) -> Any:
        """Get job application from cache."""
        return self.get_configuration()

    def set_application(self, application_data: Dict[str, Any]) -> bool:
        """Set job application in cache."""
        return self.set_configuration(application_data)

    def invalidate_application(self) -> bool:
        """Invalidate job application cache."""
        return self.invalidate_configuration()


class CompanyCacheHandler(BaseCacheHandler):
    """
    Cache handler for company data.
    """
    KEY = "company:{company_id}"
    TIMEOUT = 6 * 60 * 60  # 6 hours

    def __init__(self, redis_client, company_id: str):
        super().__init__(redis_client, company_id=company_id)

    def get_company(self) -> Any:
        """Get company from cache."""
        return self.get_configuration()

    def set_company(self, company_data: Dict[str, Any]) -> bool:
        """Set company in cache."""
        return self.set_configuration(company_data)

    def invalidate_company(self) -> bool:
        """Invalidate company cache."""
        return self.invalidate_configuration()


class UserJobInteractionCacheHandler(BaseCacheHandler):
    """
    Cache handler for user-job interactions (views, applications, etc.).
    """
    KEY = "user_job_interaction:{user_id}:{job_id}:{interaction_type}"
    TIMEOUT = 12 * 60 * 60  # 12 hours

    def __init__(self, redis_client, user_id: str, job_id: str, interaction_type: str):
        super().__init__(redis_client, user_id=user_id, job_id=job_id, interaction_type=interaction_type)

    def get_interaction(self) -> Any:
        """Get user-job interaction from cache."""
        return self.get_configuration()

    def set_interaction(self, interaction_data: Dict[str, Any]) -> bool:
        """Set user-job interaction in cache."""
        return self.set_configuration(interaction_data)

    def invalidate_interaction(self) -> bool:
        """Invalidate user-job interaction cache."""
        return self.invalidate_configuration()


# Example of a handler with additional custom logic
class UserPreferencesCacheHandler(BaseCacheHandler):
    """
    Cache handler for user preferences with custom validation.
    """
    KEY = "user_preferences:{user_id}"
    TIMEOUT = 24 * 60 * 60  # 24 hours

    def __init__(self, redis_client, user_id: str):
        super().__init__(redis_client, user_id=user_id)

    def get_preferences(self) -> Any:
        """Get user preferences from cache."""
        return self.get_configuration()

    def set_preferences(self, preferences: Dict[str, Any]) -> bool:
        """Set user preferences in cache with validation."""
        # Custom validation logic
        if not self._validate_preferences(preferences):
            return False
        
        return self.set_configuration(preferences)

    def invalidate_preferences(self) -> bool:
        """Invalidate user preferences cache."""
        return self.invalidate_configuration()

    def _validate_preferences(self, preferences: Dict[str, Any]) -> bool:
        """Validate user preferences before caching."""
        required_fields = ['theme', 'notifications', 'language']
        return all(field in preferences for field in required_fields)


# Example of a handler with computed values
class JobRecommendationsCacheHandler(BaseCacheHandler):
    """
    Cache handler for job recommendations with computed keys.
    """
    KEY = "job_recommendations:{user_id}:{skill_level}:{location}"
    TIMEOUT = 30 * 60  # 30 minutes

    def __init__(self, redis_client, user_id: str, skills: List[str], location: str):
        # Compute skill level based on skills
        skill_level = self._compute_skill_level(skills)
        super().__init__(redis_client, user_id=user_id, skill_level=skill_level, location=location)

    def get_recommendations(self) -> Any:
        """Get job recommendations from cache."""
        return self.get_configuration()

    def set_recommendations(self, recommendations: List[Dict[str, Any]]) -> bool:
        """Set job recommendations in cache."""
        return self.set_configuration(recommendations)

    def invalidate_recommendations(self) -> bool:
        """Invalidate job recommendations cache."""
        return self.invalidate_configuration()

    def _compute_skill_level(self, skills: List[str]) -> str:
        """Compute skill level based on skills list."""
        if len(skills) >= 5:
            return "expert"
        elif len(skills) >= 3:
            return "intermediate"
        else:
            return "beginner" 