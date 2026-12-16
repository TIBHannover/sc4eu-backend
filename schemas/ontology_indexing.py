from typing import Optional

from pydantic import BaseModel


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
