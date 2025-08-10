from django.core.cache import cache
from django.http import JsonResponse
from django.conf import settings
from rest_framework import status
import time
import logging
from job_aggregator.app.exceptions import RateLimitExceededError

logger = logging.getLogger(__name__)


class RateLimitMiddleware:
    """Rate limiting middleware with Redis backend."""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Skip rate limiting for health checks and static files
        if request.path in ['/job-aggregator/health/', '/static/', '/media/']:
            return self.get_response(request)
        
        # Get client IP
        client_ip = self.get_client_ip(request)
        
        # Check rate limit
        if not self.check_rate_limit(client_ip, request.path):
            logger.warning(f"Rate limit exceeded for IP: {client_ip}, path: {request.path}")
            return JsonResponse(
                {
                    'error': 'RateLimitExceeded',
                    'message': 'Rate limit exceeded. Please try again later.',
                    'code': 'RATE_LIMIT_EXCEEDED'
                },
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )
        
        return self.get_response(request)
    
    def get_client_ip(self, request):
        """Get client IP address."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', 'unknown')
    
    def check_rate_limit(self, client_ip: str, path: str) -> bool:
        """Check if request is within rate limit."""
        # Define rate limits by endpoint
        rate_limits = {
            '/job-aggregator/jobs/': 100,
            '/job-aggregator/jobs/saved/': 50,
            '/job-aggregator/jobs/export/': 10,
            '/job-aggregator/auth/': 20, 
        }
        
        # Default rate limit
        default_limit = 30
        window_seconds = 900  # 15 minutes
        
        # Get limit for this endpoint
        limit = rate_limits.get(path, default_limit)
        
        # Create cache key
        cache_key = f"rate_limit:{client_ip}:{path}"
        
        # Check current count
        current_count = cache.get(cache_key, 0)
        
        if current_count >= limit:
            return False
        
        # Increment counter
        cache.set(cache_key, current_count + 1, window_seconds)
        
        return True


class RequestLoggingMiddleware:
    """Log all requests for monitoring."""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        start_time = time.time()
        
        # Add request ID for tracking
        request.request_id = f"{int(start_time * 1000)}-{hash(request.path)}"
        
        response = self.get_response(request)
        
        # Calculate duration
        duration = time.time() - start_time
        
        # Log request details
        self.log_request(request, response, duration)
        
        return response
    
    def log_request(self, request, response, duration):
        """Log request details."""
        log_data = {
            'request_id': getattr(request, 'request_id', 'unknown'),
            'method': request.method,
            'path': request.path,
            'status_code': response.status_code,
            'duration': round(duration, 3),
            'user_id': getattr(request.user, 'id', None) if hasattr(request, 'user') else None,
            'ip_address': self.get_client_ip(request),
            'user_agent': request.META.get('HTTP_USER_AGENT', 'unknown'),
        }
        
        # Log based on status code
        if response.status_code >= 500:
            logger.error(f"Server Error: {log_data}")
        elif response.status_code >= 400:
            logger.warning(f"Client Error: {log_data}")
        else:
            logger.info(f"Request: {log_data}")
    
    def get_client_ip(self, request):
        """Get client IP address."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', 'unknown')


class SecurityHeadersMiddleware:
    """Add security headers to responses."""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        response = self.get_response(request)
        
        # Add security headers
        response['X-Content-Type-Options'] = 'nosniff'
        response['X-Frame-Options'] = 'DENY'
        response['X-XSS-Protection'] = '1; mode=block'
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        # Add CORS headers if needed
        if hasattr(request, 'request_id'):
            response['X-Request-ID'] = request.request_id
        
        return response 