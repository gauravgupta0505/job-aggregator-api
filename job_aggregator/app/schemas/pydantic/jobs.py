from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class JobType(str, Enum):
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    INTERNSHIP = "internship"

class ExperienceLevel(str, Enum):
    ENTRY = "entry"
    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"
    LEAD = "lead"
    PRINCIPAL = "principal"

class JobSearchRequestModel(BaseModel):
    keywords: Optional[str] = Field(None, description="Search keywords")
    location: Optional[str] = Field(None, description="Job location")
    job_type: Optional[JobType] = None
    experience_level: Optional[ExperienceLevel] = None
    company: Optional[str] = Field(None, description="Company name")
    page: int = Field(1, ge=1, description="Page number")
    limit: int = Field(20, ge=1, le=100, description="Items per page")
    
    @field_validator('keywords', 'location', 'company')
    @classmethod
    def validate_string_fields(cls, v):
        if v is not None and not v.strip():
            return None
        return v.strip() if v else None

class JobResponseModel(BaseModel):
    id: str
    title: str
    company: str
    location: str
    description: Optional[str]
    salary_min: Optional[float]
    salary_max: Optional[float]
    salary_currency: Optional[str]
    job_type: str
    experience_level: str
    url: str
    source: str
    posted_at: Optional[datetime]
    created_at: datetime
    
    @field_validator('id', mode='before')
    @classmethod
    def convert_id_to_string(cls, v):
        if v is not None:
            return str(v)
        return v
    
    model_config = {
        "from_attributes": True
    }

class JobListResponseModel(BaseModel):
    jobs: List[JobResponseModel]
    total: int
    page: int
    limit: int
    total_pages: int
    has_next: bool
    has_previous: bool

class JobDetailResponseModel(JobResponseModel):
    """Extended job model for detailed view with additional fields."""
    external_id: str = Field(..., description="External job ID from source")
    skills: List[str] = Field(default_factory=list, description="Required skills")
    benefits: List[str] = Field(default_factory=list, description="Job benefits")
    requirements: List[str] = Field(default_factory=list, description="Job requirements")
    rating: Optional[float] = Field(None, ge=0, le=5, description="Company rating")
    applicants_count: Optional[int] = Field(None, ge=0, description="Number of applicants")
    posted_time_ago: Optional[str] = Field(None, description="Time since posting")
    company_url: Optional[str] = Field(None, description="Company URL")
    scraped_at: datetime = Field(..., description="When job was scraped")
    
    model_config = {
        "from_attributes": True
    }

class SaveJobRequestModel(BaseModel):
    job_id: str = Field(..., description="Job ID to save")
    notes: Optional[str] = Field(None, max_length=500, description="User notes about the job")
    
    @field_validator('job_id')
    @classmethod
    def validate_job_id(cls, v):
        if not v or not v.strip():
            raise ValueError('Job ID cannot be empty')
        return v.strip()

class SaveJobResponseModel(BaseModel):
    message: str = Field(..., description="Response message")
    saved_job_id: str = Field(..., description="ID of the saved job")
    created: bool = Field(..., description="Whether this is a new save or update")
    job_title: str = Field(..., description="Title of the saved job")
    company: str = Field(..., description="Company of the saved job")
    
    @field_validator('saved_job_id', mode='before')
    @classmethod
    def convert_saved_job_id_to_string(cls, v):
        if v is not None:
            return str(v)
        return v

class JobStatsResponseModel(BaseModel):
    total_jobs: int = Field(..., description="Total number of jobs in database")
    jobs_by_source: Dict[str, int] = Field(..., description="Job count by source")
    jobs_by_type: Dict[str, int] = Field(..., description="Job count by type")
    jobs_by_location: Dict[str, int] = Field(..., description="Top job locations")
    recent_jobs_count: int = Field(..., description="Jobs posted in last 7 days")
    average_salary: Optional[float] = Field(None, description="Average salary across all jobs")
    last_updated: datetime = Field(..., description="Last time stats were updated")

class RecentJobsResponseModel(BaseModel):
    jobs: List[JobResponseModel] = Field(..., description="List of recent jobs")
    total: int = Field(..., description="Total number of recent jobs")
    cutoff_date: datetime = Field(..., description="Cutoff date for recent jobs") 