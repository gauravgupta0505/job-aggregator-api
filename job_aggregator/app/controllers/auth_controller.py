from typing import Optional
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.models import User
from rest_framework.authtoken.models import Token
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

logger = logging.getLogger(__name__)


class AuthController:
    """Controller for authentication operations."""

    def __init__(self):
        self.User = get_user_model()

    def login_user(
        self, request, request_data: LoginRequestModel
    ) -> LoginResponseModel:
        """Authenticate user and return login response."""
        try:
            user = authenticate(
                username=request_data.email, password=request_data.password
            )

            if user is None:
                raise AuthenticationError("Invalid email or password")

            if not user.is_active:
                raise AuthenticationError("User account is disabled")

            login(request, user)

            token, created = Token.objects.get_or_create(user=user)

            return LoginResponseModel(
                token=token.key,
                id=str(user.id),
                email=user.email,
                is_staff=user.is_staff,
                is_superuser=user.is_superuser,
                message="Login successful",
            )

        except AuthenticationError:
            raise
        except Exception as e:
            logger.error(f"Error in user login: {e}")
            raise ValidationError(f"Login failed: {e}")

    def register_user(
        self, request_data: RegisterRequestModel
    ) -> RegisterResponseModel:
        """Register a new user."""
        try:
            if self.User.objects.filter(email=request_data.email).exists():
                raise ValidationError("User with this email already exists")

            user = self.User.objects.create_user(
                email=request_data.email,
                password=request_data.password,
                first_name=request_data.first_name or "",
                last_name=request_data.last_name or "",
                username=request_data.email,  # Use email as username
            )
            token = Token.objects.create(user=user)

            return RegisterResponseModel(
                token=token.key,
                id=str(user.id),
                email=user.email,
                message="User created successfully",
            )

        except ValidationError:
            raise
        except Exception as e:
            logger.error(f"Error in user registration: {e}")
            raise ValidationError(f"Registration failed: {e}")

    def logout_user(self, user) -> LogoutResponseModel:
        """Logout user and invalidate token."""
        try:
            try:
                user.auth_token.delete()
            except:
                pass

            logout(user)

            return LogoutResponseModel(message="Successfully logged out")

        except Exception as e:
            logger.error(f"Error in user logout: {e}")
            raise ValidationError(f"Logout failed: {e}")

    def get_user_info(self, user) -> UserInfoResponseModel:
        """Get current user information."""
        try:
            return UserInfoResponseModel.model_validate(user)

        except Exception as e:
            logger.error(f"Error getting user info: {e}")
            raise ValidationError(f"Failed to get user info: {e}")

    def update_user_profile(self, user, update_data: dict) -> UserInfoResponseModel:
        """Update user profile information."""
        try:
            for field, value in update_data.items():
                if hasattr(user, field) and value is not None:
                    setattr(user, field, value)

            user.save()

            return UserInfoResponseModel.model_validate(user)

        except Exception as e:
            logger.error(f"Error updating user profile: {e}")
            raise ValidationError(f"Failed to update user profile: {e}")
