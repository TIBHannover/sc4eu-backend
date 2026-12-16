from typing import Optional

from pydantic import BaseModel, ConfigDict


class CreateProjectBody(BaseModel):
    name: str
    description: str
    accessType: str
    createdBy: str


class EditProjectBody(BaseModel):
    uuid: str
    projectName: str
    projectDescription: str
    accessType: str


class DeleteProjectBody(BaseModel):
    projectIdToDelete: str


class CreateProjectResponse(BaseModel):
    """result is False (with a message) if the project cannot be created."""

    result: bool
    creation: Optional[str] = None
    message: Optional[str] = None


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: Optional[str] = None
    uuid: Optional[str] = None
    description: Optional[str] = None
    access_type: Optional[str] = None
    created_by: Optional[str] = None


class ProjectsErrorResponse(BaseModel):
    projects: str


class EditProjectResponse(BaseModel):
    result: bool
    Edit: str
