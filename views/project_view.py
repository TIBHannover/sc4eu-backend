from typing import Annotated

from extensions import get_db
from fastapi import APIRouter, Depends, Query
from models import ProjectModel, UserModel, UsersProjects
from schemas.projects import CreateProjectBody, DeleteProjectBody, EditProjectBody
from schemas.users import UserAuthQuery
from sqlalchemy.orm import Session

project_router = APIRouter(tags=["project"]) 

@project_router.post("/create_new_project/")
def create_new_project(params: Annotated[UserAuthQuery, Query()], payload: CreateProjectBody, db_session: Session = Depends(get_db)):
    project_id = ProjectModel.create_new_project(db_session, payload.name, payload.description, payload.accessType, payload.createdBy)
    if not project_id:
        return {"result": False, "message": "Project name already exists, Please use any other name"}
    user_Id = UserModel.get_user_id_for_uuid(db_session, params.userId)
    if not user_Id:
        return {"result": False, "message": f'user not found for ${params.userId}'}    
    UsersProjects.add_user_project(db_session, user_Id, project_id)
    return {"result": True, "creation": 'successful'}

@project_router.get("/projectIndex/")
def get_all_projects(db_session: Session = Depends(get_db)):
    project_response = ProjectModel.get_all_projects(db_session)
    if project_response:
        all_projects = [{"name": project.name,
                            "uuid": project.uuid,
                            "description": project.description,
                            "access_type": project.access_type,
                            "created_by": project.created_by, } 
                            for project in project_response]
        return all_projects
    else:
        return {'projects': 'ERROR'}

@project_router.post("/edit_project/")
def edit_project(payload: EditProjectBody, db_session: Session = Depends(get_db)):
    ProjectModel.edit_project(db_session, payload.uuid, payload.projectName, payload.projectDescription, payload.accessType)
    return {"result": True, "Edit": 'successful'}

@project_router.post("/delete_project/")
def delete_project(payload: DeleteProjectBody, db_session: Session = Depends(get_db)):
    ProjectModel.delete_project(db_session, payload.projectIdToDelete)
    return {'success': True}
