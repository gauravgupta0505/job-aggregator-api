from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
import logging

from job_aggregator.app.schemas.pydantic.users import (
    UserProfileUpdateModel,
    UserProfileResponseModel,
    UserStatsResponseModel
)
from job_aggregator.app.exceptions import ValidationError, UserNotFoundError
from job_aggregator.app.controllers.users_controller import UsersController
from job_aggregator.app.utils import get_user_from_request

logger = logging.getLogger(__name__)


class UserProfileView(generics.RetrieveUpdateAPIView):
    """User profile management."""
    permission_classes = [IsAuthenticated]
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.controller = UsersController()
    
    def get_object(self):
        """Get current user with caching."""
        user = get_user_from_request(self.request)
        return user
    
    def get(self, request):
        """Get current user profile."""
        try:
            user = get_user_from_request(request)

            response_data = self.controller.get_user_profile(str(user.id))

            return Response(response_data.model_dump())

        except Exception as e:
            logger.error(f"Error in user profile: {e}")
            return Response({'error': 'Internal server error'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def put(self, request):
        """Update current user profile."""
        try:
            request_data = UpdateUserProfileModel.model_validate(request.data)

            user = get_user_from_request(request)

            response_data = self.controller.update_user_profile(
                user_id=str(user.id),
                update_data=request_data
            )

            return Response(response_data.model_dump())

        except ValidationError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error in user profile update: {e}")
            return Response({'error': 'Internal server error'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def patch(self, request, *args, **kwargs):
        """Partial update user profile."""
        return self.put(request, *args, **kwargs)


class UserStatsView(generics.RetrieveAPIView):
    """Get user statistics."""
    permission_classes = [IsAuthenticated]
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.controller = UsersController()
    
    def get(self, request, *args, **kwargs):
        """Get user statistics."""
        try:
            user = get_user_from_request(request)
            
            # Call controller
            response_data = self.controller.get_user_stats(str(user.id))
            
            return Response(response_data.model_dump())
            
        except UserNotFoundError as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"Error getting user stats: {e}")
            return Response({'error': 'Internal server error'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR) 