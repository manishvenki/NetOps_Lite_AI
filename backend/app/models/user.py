from typing import Optional
from pydantic import BaseModel, EmailStr, Field

from app.core.security import UserRole


class AdminCreateUserRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    role: UserRole = UserRole.EMPLOYEE
    department: str = Field(default="IT Operations", min_length=2, max_length=80)


class AdminUpdateUserRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    role: Optional[UserRole] = None
    department: Optional[str] = Field(default=None, min_length=2, max_length=80)
    is_active: Optional[bool] = None
