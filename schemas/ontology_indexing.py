from typing import Optional

from pydantic import BaseModel, ConfigDict


class OntologyIndexQuery(BaseModel):
    ontology_id: Optional[str] = None
    project_id: Optional[str] = None


class OntologyGitDataQuery(BaseModel):
    ontology_id: str


class UploadOntologyBody(BaseModel):
    name: str
    description: str
    lookup_type: str
    access_type: str
    lookup_path: str
    ontology_content: str
    project_id: str
    ontology_git_data: Optional[str] = None


class UpdateOntologyBody(UploadOntologyBody):
    ontology_id: str


class DeleteOntologyBody(BaseModel):
    ontologyIdToDelete: str


class AllowsUploadResponse(BaseModel):
    result: bool


class UploadOntologyResponse(BaseModel):
    """result is False (with a message) if the ontology already exists."""

    result: bool
    upload: Optional[str] = None
    message: Optional[str] = None


class CreateOntologyResponse(BaseModel):
    """success on creation; result False (with a message) if the ontology already exists."""

    success: Optional[bool] = None
    result: Optional[bool] = None
    message: Optional[str] = None


class OntologyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: Optional[str] = None
    uuid: Optional[str] = None
    lookup_type: Optional[str] = None
    access_type: Optional[str] = None
    lookup_path: Optional[str] = None
    description: Optional[str] = None
    project_id: Optional[str] = None


class UpdateOntologyResponse(BaseModel):
    success: bool
    message: str
    data: Optional[OntologyResponse] = None


class OntologyArchiveResponse(BaseModel):
    name: Optional[str] = None
    ontology_data: Optional[str] = None
    uuid: Optional[str] = None


class OntologyLookupError(BaseModel):
    """Answer if nothing was found: the frontend checks ontologyIndex == 'Undefined'."""

    ontologyArchive: Optional[str] = None
    ontologyIndex: Optional[str] = None
