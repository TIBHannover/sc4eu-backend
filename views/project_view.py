from typing import Annotated, Union

from extensions import get_db
from fastapi import APIRouter, Depends, Query
from models import ProjectModel, UserModel, UsersProjects
from schemas.common import SuccessResponse
from schemas.projects import (
    CreateProjectBody,
    CreateProjectResponse,
    DeleteProjectBody,
    EditProjectBody,
    EditProjectResponse,
    ProjectResponse,
    ProjectsErrorResponse,
)
from schemas.users import UserAuthQuery
from sqlalchemy.orm import Session

project_router = APIRouter(tags=["project"])


@project_router.post(
    "/create_new_project/", response_model=CreateProjectResponse, response_model_exclude_none=True
)
def create_new_project(
    params: Annotated[UserAuthQuery, Query()],
    payload: CreateProjectBody,
    db_session: Session = Depends(get_db),
):
    project_id = ProjectModel.create_new_project(
        db_session, payload.name, payload.description, payload.accessType, payload.createdBy
    )
    if not project_id:
        return CreateProjectResponse(
            result=False, message="Project name already exists, Please use any other name"
        )
    user_id = UserModel.get_user_id_for_uuid(db_session, params.userId)
    if not user_id:
        return CreateProjectResponse(result=False, message=f"user not found for {params.userId}")
    UsersProjects.add_user_project(db_session, user_id, project_id)
    return CreateProjectResponse(result=True, creation="successful")


@project_router.get(
    "/projectIndex/", response_model=Union[list[ProjectResponse], ProjectsErrorResponse]
)
def get_all_projects(db_session: Session = Depends(get_db)):
    projects = ProjectModel.get_all_projects(db_session)
    if not projects:
        return ProjectsErrorResponse(projects="ERROR")
    return [ProjectResponse.model_validate(project) for project in projects]


@project_router.post("/edit_project/", response_model=EditProjectResponse)
def edit_project(payload: EditProjectBody, db_session: Session = Depends(get_db)):
    ProjectModel.edit_project(
        db_session, payload.uuid, payload.projectName, payload.projectDescription, payload.accessType
    )
    return EditProjectResponse(result=True, Edit="successful")


@project_router.post("/delete_project/", response_model=SuccessResponse)
def delete_project(payload: DeleteProjectBody, db_session: Session = Depends(get_db)):
    ProjectModel.delete_project(db_session, payload.projectIdToDelete)
    return SuccessResponse(success=True)
