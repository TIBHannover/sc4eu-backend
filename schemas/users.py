from datetime import datetime
from typing import Optional
from uuid import UUID

from models.enums.auth_type import AuthType
from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------- query params
class UserAuthQuery(BaseModel):
    """Identity of the logged-in user, added by the Express server (userId + bToken)."""

    userId: str
    token: str


class UserIdQuery(BaseModel):
    userId: str


class ProfileQuery(BaseModel):
    """A profile can be viewed without a token, then only the public fields are returned."""

    userId: str
    token: Optional[str] = None


class EmailQuery(BaseModel):
    emailId: str


class ProjectIdsQuery(BaseModel):
    projectId: list[str]


class ProjectUserQuery(BaseModel):
    projectUuid: str
    userUuid: str


# ---------------------------------------------------------------- request bodies
class UserIdBody(BaseModel):
    userId: str


class RegisterBody(BaseModel):
    """E-mail registration sends username + password, OAuth registration sends email."""

    auth_type: AuthType
    terms_version: str
    displayName: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    token: Optional[str] = None
    email: Optional[str] = None


class LoginBody(BaseModel):
    auth_type: AuthType
    username: Optional[str] = None
    password: Optional[str] = None
    token: Optional[str] = None
    email: Optional[str] = None


class AcceptTermsBody(BaseModel):
    user_id: str
    terms_version: str


class ChangePasswordBody(BaseModel):
    currentPassword: str
    newPassword: str


class SetNewPasswordBody(BaseModel):
    user_id: str
    password: str


class UpdateUserRoleBody(BaseModel):
    userId: str
    userRole: int


class UpdateUserProjectsBody(BaseModel):
    userId: str
    projectsId: list[str]


class VerifyEmailBody(BaseModel):
    uuid: UUID


class EmailExistsBody(BaseModel):
    email_address: str


# ---------------------------------------------------------------- responses
class UserResponse(BaseModel):
    """User row of the dashboard; columns of anonymized or older accounts can be empty."""

    model_config = ConfigDict(from_attributes=True)

    uuid: UUID
    auth_type: Optional[str] = None
    display_name: Optional[str] = None
    email_valid: Optional[bool] = None
    email_address: Optional[str] = None
    role: Optional[str] = None
    active: Optional[bool] = None
    anonymized_at: Optional[datetime] = None


class RoleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    role: str = Field(validation_alias="name")
    role_id: int = Field(validation_alias="id")
