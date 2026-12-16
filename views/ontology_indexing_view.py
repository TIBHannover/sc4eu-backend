from typing import Annotated

from extensions import get_db
from fastapi import APIRouter, Depends, HTTPException, Query
from models import (
    OntologyArchiveModel,
    OntologyIndexingModel,
    UserModel,
)
from schemas.ontology_indexing import (
    DeleteOntologyBody,
    OntologyGitDataQuery,
    OntologyIndexQuery,
    UpdateOntologyBody,
    UploadOntologyBody,
)
from schemas.users import UserAuthQuery
from sqlalchemy.orm import Session

ontology_indexing_router = APIRouter(tags=["ontology_indexing"])

def require_role(*allowed_roles: str):
    def checker(
        userId: str,
        db_session: Session = Depends(get_db),
    ):
        role = UserModel.get_user_role_for_id(userId, db_session=db_session)
        if role not in allowed_roles:
            raise HTTPException(status_code=403, detail="Role not match")
        return role

    return checker

@ontology_indexing_router.get("/allows_upload/")
def allows_upload(role: str = Depends(require_role("Admin", "System Admin", "Project Admin", "Member")),):
    return {"result": True}

@ontology_indexing_router.post("/upload_ontology/")
def upload_ontology(payload: UploadOntologyBody, db_session: Session = Depends(get_db)):
    result = OntologyIndexingModel.integrate_new_ontology(db_session, payload.name, payload.lookup_type, payload.access_type, payload.lookup_path, payload.description,
                                                            payload.ontology_content, payload.project_id, payload.ontology_git_data)
    if not result:
        return {"result": False, "message": "Ontology is already exists, Please Upload any other ontology"}
    return {"result": True, "upload": 'successful'}                                                              

@ontology_indexing_router.post("/update_ontology/")
def update_ontology(payload: UpdateOntologyBody, db_session: Session = Depends(get_db)):
    res = OntologyIndexingModel.update_existing_ontology(db_session, payload.name, payload.lookup_type, payload.access_type, payload.lookup_path, payload.description,
                                                            payload.ontology_content, payload.project_id, payload.ontology_id, payload.ontology_git_data)
    if res:
        res_dict = {
            "name": res.name,
            "uuid": res.uuid,
            "lookup_type": res.lookup_type,
            "access_type": res.access_type,
            "lookup_path": res.lookup_path,
            "description": res.description,
            "project_id": res.project_id
        }

        return {"success": True, "message": "Successfully updated ontology", "data": res_dict}
    return {"success": False, "message": "Ontology already exists, please upload another"}

@ontology_indexing_router.get("/ontologyIndex/")
def ontology_indexing_api_get( params: Annotated[OntologyIndexQuery, Query()], db_session: Session = Depends(get_db)):
    if params.ontology_id:
        archive_response = OntologyArchiveModel.get_ontology_from_archive(db_session, params.ontology_id)
        if not archive_response:
            return {'ontologyArchive': 'ERROR, Something went wrong :/ '}

        ontology = {"name": archive_response.name,
                            "ontology_data": archive_response.ontology_data, "uuid": archive_response.uuid_entry}
        return ontology      
    if params.project_id:
        index_response = OntologyIndexingModel.get_ontology_index(db_session, params.project_id)
        if not index_response:
            return {'ontologyIndex': 'Undefined'}
        ontologies = [{
                'name': ontology.name,
                'uuid': ontology.uuid,
                'lookup_type': ontology.lookup_type,
                'access_type': ontology.access_type,
                'lookup_path': ontology.lookup_path,
                'description': ontology.description,
                'project_id': params.project_id
            } for ontology in index_response]
        return ontologies 

@ontology_indexing_router.post("/ontologyIndex/")
def ontology_indexing_api_post( payload: UploadOntologyBody, db_session: Session = Depends(get_db)):    
    result = OntologyIndexingModel.integrate_new_ontology(db_session, payload.name, payload.lookup_type, payload.access_type, 
                                                        payload.lookup_path, payload.description,
                                                     payload.ontology_content, payload.project_id, payload.ontology_git_data)

    if not result:
        return {"result": False, "message": "Ontology is already exists, Please Upload any other ontology"}

    return {'success': True}

@ontology_indexing_router.get("/get_ontology_gitdata/")
def get_ontology_git_data(params: Annotated[OntologyGitDataQuery, Query()], db_session: Session = Depends(get_db)):
    return OntologyArchiveModel.get_ontology_git_Data(db_session, params.ontology_id)

@ontology_indexing_router.post("/delete_ontology/")
def delete_ontology(params: Annotated[UserAuthQuery, Query()], payload: DeleteOntologyBody, db_session: Session = Depends(get_db)):    
    OntologyIndexingModel.delete_ontology_index(db_session, payload.ontologyIdToDelete)
    return {'success': True}