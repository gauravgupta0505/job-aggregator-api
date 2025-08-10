from typing import Optional, Dict, Any
from django.db.models import Count
from django.utils import timezone
from datetime import timedelta
import logging

from job_aggregator.app.models import User, SavedJob, ExportJob
from job_aggregator.app.schemas.pydantic.users import (
    UserProfileUpdateModel,
    UserProfileResponseModel,
    UserStatsResponseModel,
)
from job_aggregator.app.exceptions import ValidationError, UserNotFoundError
from job_aggregator.app.caches.redis_wrapper import RedisWrapper

logger = logging.getLogger(__name__)


class UsersController:
    """Controller for user-related operations."""
    
    def __init__(self):
        self.redis_wrapper = RedisWrapper()
    
    def get_user_profile(self, user_id: str) -> UserProfileResponseModel:
        """Get user profile information."""
        try:
            # Use cache handler for user profile
            cache_handler = self.redis_wrapper.get_user_profile_handler(user_id)
            cached_result = cache_handler.get_configuration()
            
            if cached_result:
                return UserProfileResponseModel.model_validate(cached_result)
            
            # If cache miss, fetch from database
            user = User.objects.get(id=user_id)
            return UserProfileResponseModel.model_validate(user)
            
        except User.DoesNotExist:
            raise UserNotFoundError(f"User with ID {user_id} not found")
        except Exception as e:
            logger.error(f"Error getting user profile: {e}")
            raise ValidationError(f"Failed to get user profile: {e}")
    
    def update_user_profile(self, user_id: str, update_data: UserProfileUpdateModel) -> UserProfileResponseModel:
        """Update user profile information."""
        try:
            user = User.objects.get(id=user_id)
            
            # Update user fields
            update_dict = update_data.model_dump(exclude_unset=True)
            for field, value in update_dict.items():
                if hasattr(user, field) and value is not None:
                    setattr(user, field, value)
            
            user.save()
            
            # Invalidate user profile cache
            cache_handler = self.redis_wrapper.get_user_profile_handler(user_id)
            cache_handler.invalidate_configuration()
            
            return UserProfileResponseModel.model_validate(user)
            
        except User.DoesNotExist:
            raise UserNotFoundError(f"User with ID {user_id} not found")
        except Exception as e:
            logger.error(f"Error updating user profile: {e}")
            raise ValidationError(f"Failed to update user profile: {e}")
    
    def get_user_stats(self, user_id: str) -> UserStatsResponseModel:
        """Get user statistics."""
        try:
            # Use cache handler for user stats
            cache_handler = self.redis_wrapper.get_user_stats_handler(user_id)
            cached_result = cache_handler.get_configuration()
            
            if cached_result:
                return UserStatsResponseModel.model_validate(cached_result)
            
            # If cache miss, fetch from database
            user = User.objects.get(id=user_id)
            
            # Count saved jobs
            total_saved_jobs = SavedJob.objects.filter(user=user).count()
            
            # Count applied jobs
            applied_jobs = SavedJob.objects.filter(user=user, applied=True).count()
            
            # Count exports
            total_exports = ExportJob.objects.filter(user=user).count()
            
            # Get member since date
            member_since = user.date_joined
            
            # Get last activity (most recent saved job or export)
            last_saved = SavedJob.objects.filter(user=user).order_by('-created_at').first()
            last_export = ExportJob.objects.filter(user=user).order_by('-created_at').first()
            
            last_activity = None
            if last_saved and last_export:
                last_activity = max(last_saved.created_at, last_export.created_at)
            elif last_saved:
                last_activity = last_saved.created_at
            elif last_export:
                last_activity = last_export.created_at
            
            stats = UserStatsResponseModel(
                total_saved_jobs=total_saved_jobs,
                applied_jobs=applied_jobs,
                total_exports=total_exports,
                member_since=member_since,
                last_activity=last_activity
            )
            
            return stats
            
        except User.DoesNotExist:
            raise UserNotFoundError(f"User with ID {user_id} not found")
        except Exception as e:
            logger.error(f"Error getting user stats: {e}")
            raise ValidationError(f"Failed to get user stats: {e}")
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email address."""
        try:
            return User.objects.get(email=email)
        except User.DoesNotExist:
            return None
        except Exception as e:
            logger.error(f"Error getting user by email: {e}")
            return None
    
    def create_user(self, email: str, password: str, **extra_fields) -> User:
        """Create a new user."""
        try:
            user = User.objects.create_user(
                email=email,
                password=password,
                username=email,  # Use email as username
                **extra_fields
            )
            return user
        except Exception as e:
            logger.error(f"Error creating user: {e}")
            raise ValidationError(f"Failed to create user: {e}")
    
    def delete_user(self, user_id: str) -> bool:
        """Delete a user account."""
        try:
            user = User.objects.get(id=user_id)
            user.delete()
            return True
        except User.DoesNotExist:
            raise UserNotFoundError(f"User with ID {user_id} not found")
        except Exception as e:
            logger.error(f"Error deleting user: {e}")
            raise ValidationError(f"Failed to delete user: {e}") 