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


class OntologyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: Optional[str] = None
    uuid: Optional[str] = None
    lookup_type: Optional[str] = None
    access_type: Optional[str] = None
    lookup_path: Optional[str] = None
    description: Optional[str] = None
    project_id: Optional[str] = None


class OntologyArchiveResponse(BaseModel):
    name: Optional[str] = None
    ontology_data: Optional[str] = None
    uuid: Optional[str] = None
