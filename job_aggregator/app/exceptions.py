from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
from django.utils.translation import gettext_lazy as _
import logging
from typing import Optional, Dict

logger = logging.getLogger(__name__)


class JobAggregatorException(Exception):
    """Base exception for Job Aggregator API."""
    def __init__(self, message, code=None, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, details=None):
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class ValidationError(JobAggregatorException):
    """Custom validation error."""
    def __init__(self, message="Validation error", details=None):
        super().__init__(
            message=message,
            code="VALIDATION_ERROR",
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details
        )


class JobNotFoundError(JobAggregatorException):
    """Job not found error."""
    def __init__(self, job_id=None):
        message = f"Job not found"
        if job_id:
            message = f"Job with ID {job_id} not found"
        super().__init__(
            message=message,
            code="JOB_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
            details={"job_id": str(job_id)} if job_id else {}
        )


class UserNotFoundError(JobAggregatorException):
    """User not found error."""
    def __init__(self, user_id=None):
        message = f"User not found"
        if user_id:
            message = f"User with ID {user_id} not found"
        super().__init__(
            message=message,
            code="USER_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
            details={"user_id": str(user_id)} if user_id else {}
        )


class SavedJobNotFoundError(JobAggregatorException):
    """Saved job not found error."""
    def __init__(self, saved_job_id=None):
        message = f"Saved job not found"
        if saved_job_id:
            message = f"Saved job with ID {saved_job_id} not found"
        super().__init__(
            message=message,
            code="SAVED_JOB_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
            details={"saved_job_id": str(saved_job_id)} if saved_job_id else {}
        )


class ExportJobNotFoundError(JobAggregatorException):
    """Export job not found error."""
    def __init__(self, export_id=None):
        message = f"Export job not found"
        if export_id:
            message = f"Export job with ID {export_id} not found"
        super().__init__(
            message=message,
            code="EXPORT_JOB_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
            details={"export_id": str(export_id)} if export_id else {}
        )


class JobAlreadySavedError(JobAggregatorException):
    """Job already saved error."""
    def __init__(self, job_id=None):
        message = f"Job is already saved"
        if job_id:
            message = f"Job with ID {job_id} is already saved"
        super().__init__(
            message=message,
            code="JOB_ALREADY_SAVED",
            status_code=status.HTTP_409_CONFLICT,
            details={"job_id": str(job_id)} if job_id else {}
        )


class RateLimitExceededError(JobAggregatorException):
    """Rate limit exceeded error."""
    def __init__(self, retry_after=None):
        message = "Rate limit exceeded. Please try again later."
        super().__init__(
            message=message,
            code="RATE_LIMIT_EXCEEDED",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            details={"retry_after": retry_after} if retry_after else {}
        )


class ServiceUnavailableError(JobAggregatorException):
    """Service unavailable error."""
    def __init__(self, service_name=None):
        message = "Service temporarily unavailable"
        if service_name:
            message = f"{service_name} service is temporarily unavailable"
        super().__init__(
            message=message,
            code="SERVICE_UNAVAILABLE",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            details={"service": service_name} if service_name else {}
        )


class ExportFailedError(JobAggregatorException):
    """Export failed error."""
    def __init__(self, export_id=None, reason=None):
        message = "Export failed"
        if reason:
            message = f"Export failed: {reason}"
        super().__init__(
            message=message,
            code="EXPORT_FAILED",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            details={
                "export_id": str(export_id) if export_id else None,
                "reason": reason
            }
        )


class ScrapingError(JobAggregatorException):
    """Raised when job scraping fails."""
    def __init__(self, message: str, details: Optional[Dict] = None):
        super().__init__(message, "SCRAPING_ERROR", details)


class AuthenticationError(JobAggregatorException):
    """Raised when authentication fails during scraping."""
    def __init__(self, message: str, details: Optional[Dict] = None):
        super().__init__(message, "AUTHENTICATION_ERROR", details)


class PermissionError(JobAggregatorException):
    """Permission error."""
    def __init__(self, message="Permission denied"):
        super().__init__(
            message=message,
            code="PERMISSION_ERROR",
            status_code=status.HTTP_403_FORBIDDEN
        )


def custom_exception_handler(exc, context):
    """
    Custom exception handler for consistent error responses.
    """
    # Call REST framework's default exception handler first
    response = exception_handler(exc, context)
    
    if response is not None:
        # Handle Django REST framework exceptions
        if hasattr(exc, 'detail'):
            error_data = {
                'error': exc.__class__.__name__,
                'message': str(exc.detail) if isinstance(exc.detail, str) else 'Validation error',
                'code': getattr(exc, 'code', None),
                'details': exc.detail if not isinstance(exc.detail, str) else None
            }
        else:
            error_data = {
                'error': exc.__class__.__name__,
                'message': str(exc),
                'code': getattr(exc, 'code', None),
                'details': None
            }
        
        response.data = error_data
        return response
    
    # Handle custom exceptions
    if isinstance(exc, JobAggregatorException):
        error_data = {
            'error': exc.__class__.__name__,
            'message': exc.message,
            'code': exc.code,
            'details': exc.details
        }
        
        logger.error(f"Custom exception: {exc.message}", extra={
            'exception_type': exc.__class__.__name__,
            'code': exc.code,
            'details': exc.details
        })
        
        return Response(error_data, status=exc.status_code)
    
    # Handle Django validation errors
    if isinstance(exc, DjangoValidationError):
        error_data = {
            'error': 'ValidationError',
            'message': 'Validation error',
            'code': 'VALIDATION_ERROR',
            'details': exc.message_dict if hasattr(exc, 'message_dict') else str(exc)
        }
        
        logger.error(f"Validation error: {exc}")
        return Response(error_data, status=status.HTTP_400_BAD_REQUEST)
    
    # Handle Django 404 errors
    if isinstance(exc, Http404):
        error_data = {
            'error': 'NotFound',
            'message': 'Resource not found',
            'code': 'NOT_FOUND',
            'details': None
        }
        
        logger.warning(f"404 error: {exc}")
        return Response(error_data, status=status.HTTP_404_NOT_FOUND)
    
    # Handle unexpected exceptions
    logger.error(f"Unexpected exception: {exc}", exc_info=True)
    
    error_data = {
        'error': 'InternalServerError',
        'message': 'An unexpected error occurred',
        'code': 'INTERNAL_SERVER_ERROR',
        'details': None
    }
    
    return Response(error_data, status=status.HTTP_500_INTERNAL_SERVER_ERROR) 