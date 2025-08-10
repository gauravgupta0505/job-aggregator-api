from pydantic import BaseModel, Field
from typing import Dict, Optional
from datetime import datetime


class ServiceStatusModel(BaseModel):
    """Model for individual service status."""
    status: str = Field(..., description="Service status (healthy, unhealthy, unknown)")
    error: Optional[str] = Field(None, description="Error message if service is unhealthy")


class HealthCheckResponseModel(BaseModel):
    """Model for health check response."""
    status: str = Field(..., description="Overall health status (healthy, degraded, unhealthy)")
    timestamp: datetime = Field(..., description="Timestamp of health check")
    services: Dict[str, ServiceStatusModel] = Field(..., description="Status of individual services")
    response_time: float = Field(..., description="Response time in seconds")
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "status": "healthy",
                "timestamp": "2024-01-01T00:00:00Z",
                "services": {
                    "database": {"status": "healthy", "error": None},
                    "cache": {"status": "healthy", "error": None},
                    "celery": {"status": "healthy", "error": None}
                },
                "response_time": 0.05
            }
        }
    } 