from typing import Annotated, Optional, Union

from extensions import get_db
from fastapi import APIRouter, Depends, Query, status
from models import OntologyArchiveModel, OntologyIndexingModel
from schemas.ontology_indexing import (
    AllowsUploadResponse,
    DeleteOntologyBody,
    OntologyArchiveResponse,
    OntologyGitDataQuery,
    OntologyIndexQuery,
    OntologyResponse,
    UpdateOntologyBody,
    UploadOntologyBody,
)
from schemas.users import UserAuthQuery
from sqlalchemy.orm import Session
from utils.dependencies import require_role
from utils.exceptions.ontology_exceptions import OntologyNotFoundException, OntologyQueryMissingException

ontology_indexing_router = APIRouter(tags=["ontology_indexing"])


@ontology_indexing_router.get("/allows_upload/", response_model=AllowsUploadResponse)
def allows_upload(
    role: str = Depends(require_role("Admin", "System Admin", "Project Admin", "Member")),
):
    return AllowsUploadResponse(result=True)


@ontology_indexing_router.post(
    "/upload_ontology/", response_model=OntologyResponse, status_code=status.HTTP_201_CREATED
)
def upload_ontology(payload: UploadOntologyBody, db_session: Session = Depends(get_db)):
    return OntologyIndexingModel.integrate_new_ontology(
        db_session, payload.name, payload.lookup_type, payload.access_type, payload.lookup_path,
        payload.description, payload.ontology_content, payload.project_id, payload.ontology_git_data,
    )


@ontology_indexing_router.post("/update_ontology/", response_model=OntologyResponse)
def update_ontology(payload: UpdateOntologyBody, db_session: Session = Depends(get_db)):
    return OntologyIndexingModel.update_existing_ontology(
        db_session, payload.name, payload.lookup_type, payload.access_type, payload.lookup_path,
        payload.description, payload.ontology_content, payload.project_id, payload.ontology_id,
        payload.ontology_git_data,
    )


@ontology_indexing_router.get(
    "/ontologyIndex/",
    response_model=Union[list[OntologyResponse], OntologyArchiveResponse],
    response_model_exclude_none=True,
)
def ontology_indexing_api_get(
    params: Annotated[OntologyIndexQuery, Query()], db_session: Session = Depends(get_db)
):
    if params.ontology_id:
        archive = OntologyArchiveModel.get_ontology_from_archive(db_session, params.ontology_id)
        if not archive:
            raise OntologyNotFoundException(params.ontology_id)
        return OntologyArchiveResponse(
            name=archive.name, ontology_data=archive.ontology_data, uuid=archive.uuid_entry
        )
    if params.project_id:
        index = OntologyIndexingModel.get_ontology_index(db_session, params.project_id)
        return [
            OntologyResponse.model_validate(ontology).model_copy(update={"project_id": params.project_id})
            for ontology in index
        ]
    raise OntologyQueryMissingException()


@ontology_indexing_router.get("/get_ontology_gitdata/", response_model=Optional[str])
def get_ontology_git_data(
    params: Annotated[OntologyGitDataQuery, Query()], db_session: Session = Depends(get_db)
):
    archive = OntologyArchiveModel.get_ontology_git_Data(db_session, params.ontology_id)
    return archive.ontology_git_data if archive else None


@ontology_indexing_router.post("/delete_ontology/", status_code=status.HTTP_204_NO_CONTENT)
def delete_ontology(
    params: Annotated[UserAuthQuery, Query()],
    payload: DeleteOntologyBody,
    db_session: Session = Depends(get_db),
):
    OntologyIndexingModel.delete_ontology_index(db_session, payload.ontologyIdToDelete)
