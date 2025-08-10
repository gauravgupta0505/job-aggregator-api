from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from typing import Dict, Any


class CustomPagination(PageNumberPagination):
    """Custom pagination with consistent response format."""
    page_size = 20
    page_size_query_param = 'limit'
    max_page_size = 100
    page_query_param = 'page'
    
    def get_paginated_response(self, data):
        """Return paginated response with metadata."""
        return Response({
            'results': data,
            'pagination': {
                'total': self.page.paginator.count,
                'page': self.page.number,
                'limit': self.get_page_size(self.request),
                'total_pages': self.page.paginator.num_pages,
                'has_next': self.page.has_next(),
                'has_previous': self.page.has_previous(),
            }
        })


class JobSearchPagination(CustomPagination):
    """Pagination specifically for job search results."""
    page_size = 20
    max_page_size = 50
    
    def get_paginated_response(self, data):
        """Return job search paginated response."""
        return Response({
            'jobs': data,
            'total': self.page.paginator.count,
            'page': self.page.number,
            'limit': self.get_page_size(self.request),
            'total_pages': self.page.paginator.num_pages,
            'has_next': self.page.has_next(),
            'has_previous': self.page.has_previous(),
        })


class SavedJobPagination(CustomPagination):
    """Pagination for saved jobs."""
    page_size = 20
    max_page_size = 50
    
    def get_paginated_response(self, data):
        """Return saved jobs paginated response."""
        return Response({
            'saved_jobs': data,
            'total': self.page.paginator.count,
            'page': self.page.number,
            'limit': self.get_page_size(self.request),
            'total_pages': self.page.paginator.num_pages,
            'has_next': self.page.has_next(),
            'has_previous': self.page.has_previous(),
        })


class CursorPagination(PageNumberPagination):
    """Cursor-based pagination for better performance with large datasets."""
    page_size = 20
    page_size_query_param = 'limit'
    max_page_size = 100
    cursor_query_param = 'cursor'
    
    def get_paginated_response(self, data):
        """Return cursor paginated response."""
        return Response({
            'results': data,
            'pagination': {
                'next_cursor': self.get_next_cursor(),
                'previous_cursor': self.get_previous_cursor(),
                'has_next': self.page.has_next(),
                'has_previous': self.page.has_previous(),
            }
        })
    
    def get_next_cursor(self):
        """Get next cursor value."""
        if self.page.has_next():
            return self.page.next_page_number()
        return None
    
    def get_previous_cursor(self):
        """Get previous cursor value."""
        if self.page.has_previous():
            return self.page.previous_page_number()
        return None 