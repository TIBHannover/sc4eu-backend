from typing import Annotated, Optional, Union

from extensions import get_db
from fastapi import APIRouter, Depends, Query
from models import OntologyArchiveModel, OntologyIndexingModel
from schemas.common import SuccessResponse
from schemas.ontology_indexing import (
    AllowsUploadResponse,
    CreateOntologyResponse,
    DeleteOntologyBody,
    OntologyArchiveResponse,
    OntologyGitDataQuery,
    OntologyIndexQuery,
    OntologyLookupError,
    OntologyResponse,
    UpdateOntologyBody,
    UpdateOntologyResponse,
    UploadOntologyBody,
    UploadOntologyResponse,
)
from schemas.users import UserAuthQuery
from sqlalchemy.orm import Session
from utils.dependencies import require_role

ontology_indexing_router = APIRouter(tags=["ontology_indexing"])

ALREADY_EXISTS = "Ontology is already exists, Please Upload any other ontology"


@ontology_indexing_router.get("/allows_upload/", response_model=AllowsUploadResponse)
def allows_upload(
    role: str = Depends(require_role("Admin", "System Admin", "Project Admin", "Member")),
):
    return AllowsUploadResponse(result=True)


@ontology_indexing_router.post(
    "/upload_ontology/", response_model=UploadOntologyResponse, response_model_exclude_none=True
)
def upload_ontology(payload: UploadOntologyBody, db_session: Session = Depends(get_db)):
    result = OntologyIndexingModel.integrate_new_ontology(
        db_session, payload.name, payload.lookup_type, payload.access_type, payload.lookup_path,
        payload.description, payload.ontology_content, payload.project_id, payload.ontology_git_data,
    )
    if not result:
        return UploadOntologyResponse(result=False, message=ALREADY_EXISTS)
    return UploadOntologyResponse(result=True, upload="successful")


@ontology_indexing_router.post(
    "/update_ontology/", response_model=UpdateOntologyResponse, response_model_exclude_none=True
)
def update_ontology(payload: UpdateOntologyBody, db_session: Session = Depends(get_db)):
    res = OntologyIndexingModel.update_existing_ontology(
        db_session, payload.name, payload.lookup_type, payload.access_type, payload.lookup_path,
        payload.description, payload.ontology_content, payload.project_id, payload.ontology_id,
        payload.ontology_git_data,
    )
    if res:
        return UpdateOntologyResponse(
            success=True,
            message="Successfully updated ontology",
            data=OntologyResponse.model_validate(res),
        )
    return UpdateOntologyResponse(success=False, message="Ontology already exists, please upload another")


@ontology_indexing_router.get(
    "/ontologyIndex/",
    response_model=Union[list[OntologyResponse], OntologyArchiveResponse, OntologyLookupError],
    response_model_exclude_none=True,
)
def ontology_indexing_api_get(
    params: Annotated[OntologyIndexQuery, Query()], db_session: Session = Depends(get_db)
):
    if params.ontology_id:
        archive = OntologyArchiveModel.get_ontology_from_archive(db_session, params.ontology_id)
        if not archive:
            return OntologyLookupError(ontologyArchive="ERROR, Something went wrong :/ ")
        return OntologyArchiveResponse(
            name=archive.name, ontology_data=archive.ontology_data, uuid=archive.uuid_entry
        )
    if params.project_id:
        index = OntologyIndexingModel.get_ontology_index(db_session, params.project_id)
        if not index:
            return OntologyLookupError(ontologyIndex="Undefined")
        return [
            OntologyResponse.model_validate(ontology).model_copy(update={"project_id": params.project_id})
            for ontology in index
        ]
    return OntologyLookupError(ontologyIndex="ERROR")


@ontology_indexing_router.post(
    "/ontologyIndex/", response_model=CreateOntologyResponse, response_model_exclude_none=True
)
def ontology_indexing_api_post(payload: UploadOntologyBody, db_session: Session = Depends(get_db)):
    result = OntologyIndexingModel.integrate_new_ontology(
        db_session, payload.name, payload.lookup_type, payload.access_type, payload.lookup_path,
        payload.description, payload.ontology_content, payload.project_id, payload.ontology_git_data,
    )
    if not result:
        return CreateOntologyResponse(result=False, message=ALREADY_EXISTS)
    return CreateOntologyResponse(success=True)


@ontology_indexing_router.get("/get_ontology_gitdata/", response_model=Optional[str])
def get_ontology_git_data(
    params: Annotated[OntologyGitDataQuery, Query()], db_session: Session = Depends(get_db)
):
    archive = OntologyArchiveModel.get_ontology_git_Data(db_session, params.ontology_id)
    return archive.ontology_git_data if archive else None


@ontology_indexing_router.post("/delete_ontology/", response_model=SuccessResponse)
def delete_ontology(
    params: Annotated[UserAuthQuery, Query()],
    payload: DeleteOntologyBody,
    db_session: Session = Depends(get_db),
):
    OntologyIndexingModel.delete_ontology_index(db_session, payload.ontologyIdToDelete)
    return SuccessResponse(success=True)
