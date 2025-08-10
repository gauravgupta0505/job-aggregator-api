from pydantic import BaseModel, Field, field_validator
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class ExportFormat(str, Enum):
    CSV = "csv"
    JSON = "json"
    EXCEL = "excel"


class ExportStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ExportFiltersModel(BaseModel):
    applied_only: Optional[bool] = Field(False, description="Export only applied jobs")
    date_from: Optional[datetime] = Field(None, description="Start date for filtering")
    date_to: Optional[datetime] = Field(None, description="End date for filtering")
    job_type: Optional[str] = Field(None, description="Filter by job type")
    company: Optional[str] = Field(None, description="Filter by company")
    keywords: Optional[str] = Field(None, description="Filter by keywords")

    @field_validator("date_from", "date_to")
    @classmethod
    def validate_dates(cls, v):
        if v is not None and not isinstance(v, datetime):
            try:
                return datetime.fromisoformat(v)
            except ValueError:
                raise ValueError("Invalid date format. Use ISO format (YYYY-MM-DD)")
        return v


class ExportRequestModel(BaseModel):
    filters: Optional[ExportFiltersModel] = Field(None, description="Export filters")


class ExportJobResponseModel(BaseModel):
    id: str = Field(..., description="Export job ID")
    user_id: str = Field(..., description="User ID who requested export")
    status: ExportStatus = Field(..., description="Export job status")
    filters: Optional[Dict[str, Any]] = Field(None, description="Export filters")
    file_url: Optional[str] = Field(
        None, description="Download URL for completed export"
    )
    error_message: Optional[str] = Field(
        None, description="Error message if export failed"
    )
    created_at: datetime = Field(..., description="Export job creation time")
    completed_at: Optional[datetime] = Field(None, description="Export completion time")

    @field_validator("id", "user_id", mode="before")
    @classmethod
    def convert_ids_to_strings(cls, v):
        if v is not None:
            return str(v)
        return v

    model_config = {"from_attributes": True}


class ExportCreateResponseModel(BaseModel):
    export_id: str = Field(..., description="Export job ID")
    status: str = Field(..., description="Export job status")
    estimated_completion: Optional[str] = Field(
        None, description="Estimated completion time"
    )
    message: str = Field(..., description="Response message")

    @field_validator("export_id", mode="before")
    @classmethod
    def convert_export_id_to_string(cls, v):
        if v is not None:
            return str(v)
        return v


class ExportListResponseModel(BaseModel):
    exports: List[ExportJobResponseModel] = Field(
        ..., description="List of export jobs"
    )
    total: int = Field(..., description="Total number of export jobs")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")
    has_next: bool = Field(..., description="Whether there are more pages")
    has_previous: bool = Field(..., description="Whether there are previous pages")
