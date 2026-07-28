import uuid

from pydantic import BaseModel, EmailStr, Field

from marta_core.enums import UserRole


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105


class UserInfo(BaseModel):
    id: uuid.UUID
    email: str
    role: UserRole
