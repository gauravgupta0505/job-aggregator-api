from rest_framework import status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
import logging

from job_aggregator.app.schemas.pydantic.exports import (
    ExportRequestModel,
    ExportJobResponseModel,
    ExportCreateResponseModel,
    ExportListResponseModel
)
from job_aggregator.app.exceptions import ValidationError, ExportJobNotFoundError
from job_aggregator.app.controllers.exports_controller import ExportsController
from job_aggregator.app.utils import get_user_from_request

logger = logging.getLogger(__name__)


class ExportJobsView(APIView):
    """Export jobs asynchronously."""

    permission_classes = [IsAuthenticated]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.controller = ExportsController()

    def post(self, request):
        """Create a new export job."""
        try:
            request_data = ExportRequestModel.model_validate(request.data)

            user = get_user_from_request(request)

            response_data = self.controller.create_export_job(
                user_id=str(user.id),
                request_data=request_data
            )

            return Response(response_data.model_dump(), status=status.HTTP_201_CREATED)

        except ValidationError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error in export creation: {e}")
            return Response({'error': 'Internal server error'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def list(self, request):
        """List user's export jobs."""
        try:
            user = get_user_from_request(request)

            response_data = self.controller.get_user_exports(str(user.id))

            return Response(response_data.model_dump())

        except Exception as e:
            logger.error(f"Error in export list: {e}")
            return Response({'error': 'Internal server error'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def retrieve(self, request, pk=None):
        """Get specific export job details."""
        try:
            user = get_user_from_request(request)

            response_data = self.controller.get_export_job(
                user_id=str(user.id),
                export_id=pk
            )

            return Response(response_data.model_dump())

        except ExportJobNotFoundError as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"Error in export retrieve: {e}")
            return Response({'error': 'Internal server error'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
