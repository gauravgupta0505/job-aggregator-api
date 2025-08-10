from pydantic import BaseModel, Field, field_validator, EmailStr
from typing import Optional
from datetime import datetime

class UserProfileUpdateModel(BaseModel):
    first_name: Optional[str] = Field(None, max_length=50, description="User first name")
    last_name: Optional[str] = Field(None, max_length=50, description="User last name")
    bio: Optional[str] = Field(None, max_length=500, description="User bio")
    phone: Optional[str] = Field(None, max_length=20, description="User phone number")
    location: Optional[str] = Field(None, max_length=100, description="User location")
    skills: Optional[list] = Field(None, description="User skills")
    experience_years: Optional[int] = Field(None, ge=0, le=50, description="Years of experience")
    
    @field_validator('first_name', 'last_name', 'bio', 'phone', 'location')
    @classmethod
    def validate_string_fields(cls, v):
        if v is not None and not v.strip():
            return None
        return v.strip() if v else None
    
    @field_validator('skills')
    @classmethod
    def validate_skills(cls, v):
        if v is not None and not isinstance(v, list):
            raise ValueError('Skills must be a list')
        if v is not None:
            return [skill.strip() for skill in v if skill and skill.strip()]
        return v

class UserProfileResponseModel(BaseModel):
    id: str = Field(..., description="User ID")
    email: str = Field(..., description="User email")
    first_name: str = Field(..., description="User first name")
    last_name: str = Field(..., description="User last name")
    bio: Optional[str] = Field(None, description="User bio")
    phone: Optional[str] = Field(None, description="User phone number")
    location: Optional[str] = Field(None, description="User location")
    skills: Optional[list] = Field(None, description="User skills")
    experience_years: Optional[int] = Field(None, description="Years of experience")
    is_staff: bool = Field(..., description="Whether user is staff")
    is_superuser: bool = Field(..., description="Whether user is superuser")
    date_joined: datetime = Field(..., description="User registration date")
    last_login: Optional[datetime] = Field(None, description="Last login date")
    
    @field_validator('id', mode='before')
    @classmethod
    def convert_id_to_string(cls, v):
        if v is not None:
            return str(v)
        return v
    
    model_config = {
        "from_attributes": True
    }

class UserStatsResponseModel(BaseModel):
    total_saved_jobs: int = Field(..., description="Total number of saved jobs")
    applied_jobs: int = Field(..., description="Number of applied jobs")
    total_exports: int = Field(..., description="Total number of exports created")
    member_since: datetime = Field(..., description="User registration date")
    last_activity: Optional[datetime] = Field(None, description="Last user activity")
    
    model_config = {
        "from_attributes": True
    }
