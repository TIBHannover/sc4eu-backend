from pydantic import BaseModel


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
