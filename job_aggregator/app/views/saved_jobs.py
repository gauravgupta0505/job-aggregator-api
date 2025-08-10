from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from django.core.paginator import Paginator
from django.utils import timezone
import logging

from job_aggregator.app.models import SavedJob
from job_aggregator.app.schemas.pydantic.saved_jobs import (
    SavedJobRequestModel, 
    SavedJobFiltersModel,
    UpdateSavedJobModel
)
from job_aggregator.app.exceptions import SavedJobNotFoundError, ValidationError
from job_aggregator.app.utils import get_user_from_request
from job_aggregator.app.pagination import SavedJobPagination
from job_aggregator.app.controllers.saved_jobs_controller import SavedJobsController

logger = logging.getLogger(__name__)

class SaveJobView(APIView):
    permission_classes = [IsAuthenticated]
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.controller = SavedJobsController()
    
    def post(self, request, *args, **kwargs):
        """Save a job for the authenticated user."""
        try:
            job_id = kwargs.get('job_id')
            
            request_data = SavedJobRequestModel(
                job_id=str(job_id),
                notes=request.data.get('notes')
            )
            
            user = get_user_from_request(request)
            
            result = self.controller.save_job(
                user_id=str(user.id),
                request_data=request_data
            )
            
            return Response(result.model_dump(), status=status.HTTP_201_CREATED)
            
        except ValidationError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error in save job: {e}")
            return Response({'error': 'Internal server error'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class SavedJobViewSet(viewsets.ModelViewSet):
    """ViewSet for saved jobs management."""
    pagination_class = SavedJobPagination
    permission_classes = [IsAuthenticated]
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.controller = SavedJobsController()
    
    def get_queryset(self):
        """Get saved jobs for the authenticated user."""
        user = get_user_from_request(self.request)
        return SavedJob.objects.filter(user=user).select_related('job')
    
    def list(self, request, *args, **kwargs):
        """List saved jobs with filtering."""
        try:
            filter_serializer = SavedJobFiltersModel(
                applied_only=request.query_params.get('applied_only', 'false').lower() == 'true',
                date_from=request.query_params.get('date_from'),
                date_to=request.query_params.get('date_to'),
                job_type=request.query_params.get('job_type'),
                company=request.query_params.get('company'),
                page=int(request.query_params.get('page', 1)),
                limit=int(request.query_params.get('limit', 20))
            )
            
            user = get_user_from_request(request)
            
            response_data = self.controller.get_saved_jobs(
                user_id=str(user.id),
                filters=filter_serializer
            )
            
            return Response(response_data.model_dump())
            
        except ValidationError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error in saved jobs list: {e}")
            return Response({'error': 'Internal server error'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def retrieve(self, request, *args, **kwargs):
        """Get a specific saved job."""
        try:
            user = get_user_from_request(request)
            
            response_data = self.controller.get_saved_job(
                user_id=str(user.id),
                saved_job_id=kwargs.get('pk')
            )
            
            return Response(response_data.model_dump())
            
        except SavedJobNotFoundError as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"Error in saved job retrieve: {e}")
            return Response({'error': 'Internal server error'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def update(self, request, *args, **kwargs):
        """Update a saved job."""
        try:
            update_data = UpdateSavedJobModel(
                notes=request.data.get('notes'),
                applied_at=request.data.get('applied_at')
            )
            
            user = get_user_from_request(request)
            
            response_data = self.controller.update_saved_job(
                user_id=str(user.id),
                saved_job_id=kwargs.get('pk'),
                update_data=update_data
            )
            
            return Response(response_data.model_dump())
            
        except SavedJobNotFoundError as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)
        except ValidationError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error in saved job update: {e}")
            return Response({'error': 'Internal server error'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def destroy(self, request, *args, **kwargs):
        """Delete a saved job."""
        try:
            user = get_user_from_request(request)
            
            self.controller.delete_saved_job(
                user_id=str(user.id),
                saved_job_id=kwargs.get('pk')
            )
            
            return Response(status=status.HTTP_204_NO_CONTENT)
            
        except SavedJobNotFoundError as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"Error in saved job delete: {e}")
            return Response({'error': 'Internal server error'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=True, methods=['post'])
    def mark_applied(self, request, pk=None):
        """Mark saved job as applied."""
        try:
            user = get_user_from_request(request)
            
            result = self.controller.mark_job_applied(
                user_id=str(user.id),
                saved_job_id=pk
            )
            
            return Response(result.model_dump())
            
        except SavedJobNotFoundError as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"Error in mark applied: {e}")
            return Response({'error': 'Internal server error'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR) 