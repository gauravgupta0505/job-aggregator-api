from pydantic import BaseModel, Field, field_validator, EmailStr
from typing import Optional
from datetime import datetime

class LoginRequestModel(BaseModel):
    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., min_length=1, description="User password")

class RegisterRequestModel(BaseModel):
    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., min_length=8, description="User password (min 8 characters)")
    first_name: Optional[str] = Field(None, max_length=50, description="User first name")
    last_name: Optional[str] = Field(None, max_length=50, description="User last name")
    
    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        return v

class AuthResponseModel(BaseModel):
    token: str = Field(..., description="Authentication token")
    id: str = Field(..., description="User ID")
    email: str = Field(..., description="User email")
    message: Optional[str] = Field(None, description="Response message")
    
    @field_validator('id', mode='before')
    @classmethod
    def convert_id_to_string(cls, v):
        if v is not None:
            return str(v)
        return v

class LoginResponseModel(AuthResponseModel):
    is_staff: bool = Field(..., description="Whether user is staff")
    is_superuser: bool = Field(..., description="Whether user is superuser")

class RegisterResponseModel(AuthResponseModel):
    pass

class LogoutResponseModel(BaseModel):
    message: str = Field(..., description="Logout message")

class UserInfoResponseModel(BaseModel):
    id: str = Field(..., description="User ID")
    email: str = Field(..., description="User email")
    first_name: str = Field(..., description="User first name")
    last_name: str = Field(..., description="User last name")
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