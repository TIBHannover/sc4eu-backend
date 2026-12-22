from typing import Annotated

from extensions import get_db
from fastapi import APIRouter, Depends, Query, status
from models import ProjectModel, UserModel, UsersProjects
from schemas.projects import (
    CreateProjectBody,
    DeleteProjectBody,
    EditProjectBody,
    ProjectResponse,
)
from schemas.users import UserAuthQuery
from sqlalchemy.orm import Session
from utils.exceptions.user_exceptions import UserNotFoundException

project_router = APIRouter(tags=["project"])


@project_router.post(
    "/create_new_project/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED
)
def create_new_project(
    params: Annotated[UserAuthQuery, Query()],
    payload: CreateProjectBody,
    db_session: Session = Depends(get_db),
):
    user_id = UserModel.get_user_id_for_uuid(db_session, params.userId)
    if not user_id:
        raise UserNotFoundException(params.userId)
    project = ProjectModel.create_new_project(
        db_session, payload.name, payload.description, payload.accessType, payload.createdBy
    )
    UsersProjects.add_user_project(db_session, user_id, project.id)
    return project


@project_router.get("/projectIndex/", response_model=list[ProjectResponse])
def get_all_projects(db_session: Session = Depends(get_db)):
    return ProjectModel.get_all_projects(db_session)


@project_router.post("/edit_project/", status_code=status.HTTP_204_NO_CONTENT)
def edit_project(payload: EditProjectBody, db_session: Session = Depends(get_db)):
    ProjectModel.edit_project(
        db_session, payload.uuid, payload.projectName, payload.projectDescription, payload.accessType
    )


@project_router.post("/delete_project/", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(payload: DeleteProjectBody, db_session: Session = Depends(get_db)):
    ProjectModel.delete_project(db_session, payload.projectIdToDelete)
