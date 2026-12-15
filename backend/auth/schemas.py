from typing import Optional

from pydantic import BaseModel, Field, field_validator


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=150)
    password: str = Field(min_length=1, max_length=256)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    role: str
    is_active: bool


class LoginResponse(BaseModel):
    user: UserResponse


class MessageResponse(BaseModel):
    message: str


class CreateUserRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=3, max_length=150)
    password: str = Field(min_length=12, max_length=256)
    role: str = Field(pattern=r"^(Admin|Administrator|Procurement Manager)$")

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class UpdateUserRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    role: Optional[str] = Field(default=None, pattern=r"^(Admin|Administrator|Procurement Manager)$")
    is_active: Optional[bool] = None
