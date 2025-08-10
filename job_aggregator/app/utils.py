from django.contrib.auth import get_user_model
from rest_framework.request import Request
from typing import Dict, Any, Optional
import logging
from job_aggregator.app.exceptions import ValidationError

User = get_user_model()
logger = logging.getLogger(__name__)


def get_user_from_request(request: Request) -> User:
    """Get user from request with proper error handling."""
    if not request.user.is_authenticated:
        raise ValidationError("User not authenticated")
    return request.user


def get_client_ip(request: Request) -> str:
    """Get client IP address from request."""
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "unknown")
