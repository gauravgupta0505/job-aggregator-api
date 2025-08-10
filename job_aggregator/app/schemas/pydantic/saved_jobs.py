from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class JobType(str, Enum):
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    INTERNSHIP = "internship"

class SavedJobRequestModel(BaseModel):
    job_id: str = Field(..., description="Job ID to save")
    notes: Optional[str] = Field(None, max_length=500, description="User notes")
    
    @field_validator('job_id')
    @classmethod
    def validate_job_id(cls, v):
        if not v or not v.strip():
            raise ValueError('Job ID cannot be empty')
        return v.strip()

class SavedJobFiltersModel(BaseModel):
    applied_only: Optional[bool] = False
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    job_type: Optional[JobType] = None
    company: Optional[str] = None
    page: int = Field(1, ge=1, description="Page number")
    limit: int = Field(20, ge=1, le=100, description="Items per page")

class SavedJobResponseModel(BaseModel):
    id: str
    job_title: str
    company: str
    location: str
    salary_range: Optional[str]
    job_url: str
    saved_date: datetime
    applied_date: Optional[datetime]
    notes: Optional[str]
    job_type: str
    experience_level: str
    
    @field_validator('id', mode='before')
    @classmethod
    def convert_id_to_string(cls, v):
        if v is not None:
            return str(v)
        return v
    
    model_config = {
        "from_attributes": True
    }

class SavedJobListResponseModel(BaseModel):
    saved_jobs: List[SavedJobResponseModel]
    total: int
    page: int
    limit: int
    total_pages: int
    has_next: bool
    has_previous: bool

class UpdateSavedJobModel(BaseModel):
    notes: Optional[str] = Field(None, max_length=500)
    applied_at: Optional[datetime] = None 