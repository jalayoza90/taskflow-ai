from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, SecretStr, field_validator

from app.models.organization import OrganizationRole


class Credentials(BaseModel):
    email: EmailStr
    password: SecretStr = Field(min_length=1, max_length=128)


class RegistrationRequest(Credentials):
    password: SecretStr = Field(min_length=12, max_length=128)
    organization_name: str = Field(min_length=2, max_length=160)

    @field_validator("organization_name")
    @classmethod
    def organization_name_must_not_be_blank(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 2:
            raise ValueError("Organization name must contain at least two non-space characters.")
        return normalized


class LoginRequest(Credentials):
    pass


class UserSummary(BaseModel):
    id: UUID
    email: EmailStr
    created_at: datetime

    model_config = {"from_attributes": True}


class OrganizationSummary(BaseModel):
    id: UUID
    name: str
    role: OrganizationRole


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserSummary


class CurrentUserResponse(UserSummary):
    organizations: list[OrganizationSummary]


class MessageResponse(BaseModel):
    message: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=32, max_length=256)
    new_password: SecretStr = Field(min_length=12, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: SecretStr = Field(min_length=1, max_length=128)
    new_password: SecretStr = Field(min_length=12, max_length=128)


class OrganizationResponse(BaseModel):
    id: UUID
    name: str
    role: OrganizationRole


class OrganizationMemberResponse(BaseModel):
    user_id: UUID
    email: EmailStr
    role: OrganizationRole


class PasswordPolicy(BaseModel):
    password: SecretStr = Field(min_length=12, max_length=128)
