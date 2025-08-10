"""
Authentication views for the Job Aggregator API.
"""

from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
import logging

from job_aggregator.app.schemas.pydantic.auth import (
    LoginRequestModel,
    RegisterRequestModel,
    LoginResponseModel,
    RegisterResponseModel,
    LogoutResponseModel,
    UserInfoResponseModel,
)
from job_aggregator.app.exceptions import ValidationError, AuthenticationError
from job_aggregator.app.controllers.auth_controller import AuthController

logger = logging.getLogger(__name__)


class LoginView(APIView):
    """User login endpoint."""

    permission_classes = [AllowAny]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.controller = AuthController()

    def post(self, request):
        """Authenticate user and return token."""
        try:
            request_data = LoginRequestModel.model_validate(request.data)
            
            response_data = self.controller.login_user(request, request_data)
            
            return Response(response_data.model_dump())
            
        except ValidationError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except AuthenticationError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        except Exception as e:
            logger.error(f"Error in login: {e}")
            return Response(
                {"error": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class LogoutView(APIView):
    """User logout endpoint."""

    permission_classes = [IsAuthenticated]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.controller = AuthController()

    def post(self, request):
        """Logout user and invalidate token."""
        try:
            response_data = self.controller.logout_user(request.user)
            
            return Response(response_data.model_dump())
            
        except ValidationError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            logger.error(f"Error in logout: {e}")
            return Response(
                {"error": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class RegisterView(APIView):
    """User registration endpoint."""

    permission_classes = [AllowAny]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.controller = AuthController()

    def post(self, request):
        """Register a new user."""
        try:
            request_data = RegisterRequestModel.model_validate(request.data)
            
            response_data = self.controller.register_user(request_data)
            
            return Response(
                response_data.model_dump(),
                status=status.HTTP_201_CREATED,
            )
            
        except ValidationError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            logger.error(f"Error in registration: {e}")
            return Response(
                {"error": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class UserInfoView(APIView):
    """Get current user information."""

    permission_classes = [IsAuthenticated]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.controller = AuthController()

    def get(self, request):
        """Get current user info."""
        try:
            response_data = self.controller.get_user_info(request.user)
            
            return Response(response_data.model_dump())
            
        except ValidationError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            logger.error(f"Error getting user info: {e}")
            return Response(
                {"error": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
