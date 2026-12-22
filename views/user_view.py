from typing import Annotated

from extensions import get_db
from fastapi import APIRouter, Depends, Query, status
from models import ProjectModel, Role, UserModel, UsersProjects
from models.enums.auth_type import OAUTH_AUTH_TYPES, AuthType
from schemas.users import (
    AcceptTermsBody,
    AuthResponse,
    ChangePasswordBody,
    EmailExistsBody,
    EmailLookupResponse,
    EmailQuery,
    HeaderResponse,
    LoginBody,
    ProfileQuery,
    ProfileResponse,
    ProjectDetailResponse,
    ProjectIdsQuery,
    ProjectUserQuery,
    RegisterBody,
    RoleResponse,
    SetNewPasswordBody,
    TermsAcceptedResponse,
    UpdateUserProjectsBody,
    UpdateUserRoleBody,
    UserAuthQuery,
    UserIdBody,
    UserIdQuery,
    UserResponse,
    VerifyEmailBody,
)
from sqlalchemy.orm import Session
from utils.dependencies import require_role
from utils.exceptions.auth_exceptions import (
    UnsupportedAuthTypeException,
    WrongPasswordException,
)
from utils.exceptions.project_exceptions import ProjectNotFoundException
from utils.exceptions.user_exceptions import UserNotFoundException

users_router = APIRouter(tags=["users"])


# ---------------------------------------------------------------- registration, login
@users_router.post("/users/register/", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register_user(payload: RegisterBody, db_session: Session = Depends(get_db)):
    params = payload.model_dump(mode="json", exclude_none=True)
    if payload.auth_type == AuthType.LOCAL:
        return UserModel.create_user_from_email(db_session, params)
    if payload.auth_type in OAUTH_AUTH_TYPES:
        return UserModel.create_user_oauth(db_session, params)
    raise UnsupportedAuthTypeException(payload.auth_type.value)


@users_router.post("/users/login/", response_model=AuthResponse)
def user_login(payload: LoginBody, db_session: Session = Depends(get_db)):
    if payload.auth_type == AuthType.LOCAL:
        return UserModel.login_local_user(db_session, payload.username, payload.password)
    if payload.auth_type in OAUTH_AUTH_TYPES:
        return UserModel.login_oauth_user(db_session, payload.email)
    raise UnsupportedAuthTypeException(payload.auth_type.value)


@users_router.get("/users/header/", response_model=HeaderResponse)
def users_header(
    params: Annotated[UserAuthQuery, Query()],
    db_session: Session = Depends(get_db),
):
    return UserModel.get_header_info_for_user(db_session, params.userId, params.token)


@users_router.post("/users/accept_terms/", response_model=TermsAcceptedResponse)
def users_accept_terms(payload: AcceptTermsBody, db_session: Session = Depends(get_db)):
    terms_version = UserModel.accept_terms(db_session, payload.user_id, payload.terms_version)
    return TermsAcceptedResponse(terms_version=terms_version)


@users_router.post("/users/edit_email_valid/", status_code=status.HTTP_204_NO_CONTENT)
def edit_user_email_valid(payload: VerifyEmailBody, db_session: Session = Depends(get_db)):
    UserModel.edit_email_valid(db_session, payload.uuid)


# ---------------------------------------------------------------- passwords
@users_router.post("/users/updatePassword/", status_code=status.HTTP_204_NO_CONTENT)
def update_user_password(
    params: Annotated[UserIdQuery, Query()],
    payload: ChangePasswordBody,
    db_session: Session = Depends(get_db),
):
    if not UserModel.verify_user_password(db_session, params.userId, payload.currentPassword):
        raise WrongPasswordException()
    UserModel.update_password(db_session, params.userId, payload.newPassword)


@users_router.post("/users/set_new_password/", status_code=status.HTTP_204_NO_CONTENT)
def set_new_password(payload: SetNewPasswordBody, db_session: Session = Depends(get_db)):
    UserModel.update_password(db_session, payload.user_id, payload.password)


@users_router.post("/users/email_exists/", response_model=EmailLookupResponse)
def email_exists(payload: EmailExistsBody, db_session: Session = Depends(get_db)):
    return _email_lookup(db_session, payload.email_address)


@users_router.get("/user/doesUserExist/", response_model=EmailLookupResponse)
def is_email_exist(params: Annotated[EmailQuery, Query()], db_session: Session = Depends(get_db)):
    return _email_lookup(db_session, params.emailId)


def _email_lookup(db_session, email):
    user = UserModel.find_user_by_email(db_session, email)
    if user is None:
        return EmailLookupResponse(exists=False)
    return EmailLookupResponse(exists=True, user_id=str(user.uuid), display_name=str(user.display_name))


# ---------------------------------------------------------------- account
@users_router.post("/users/request_deletion/", status_code=status.HTTP_204_NO_CONTENT)
def users_request_deletion(payload: UserIdBody, db_session: Session = Depends(get_db)):
    UserModel.request_deletion(db_session, payload.userId)


@users_router.post("/users/delete/", status_code=status.HTTP_204_NO_CONTENT)
def users_delete(
    params: Annotated[UserIdQuery, Query()],
    db_session: Session = Depends(get_db),
):
    UserModel.delete_user(db_session, params.userId)


@users_router.get(
    "/users/viewProfile/", response_model=ProfileResponse, response_model_exclude_none=True
)
def view_profile(params: Annotated[ProfileQuery, Query()], db_session: Session = Depends(get_db)):
    return UserModel.get_profile_info(db_session, params.userId, params.token)


@users_router.post("/users/viewProfile/", status_code=status.HTTP_204_NO_CONTENT)
def view_profile_post(
    params: Annotated[UserAuthQuery, Query()],
    db_session: Session = Depends(get_db),
):
    UserModel.update_user_settings(db_session, params.userId, params.token)


# ---------------------------------------------------------------- users and roles
@users_router.get("/admin/dashboard/", response_model=list[UserResponse])
def admin_dashboard(
    role: str = Depends(require_role("Admin", "System Admin", "Project Admin")),
    db_session: Session = Depends(get_db),
):
    return UserModel.get_all_users_for_dashboard(db_session)


@users_router.get("/users/all/", response_model=list[UserResponse])
def get_users_all(db_session: Session = Depends(get_db)):
    return UserModel.get_all_users_for_dashboard(db_session)


@users_router.get("/users/getAllSystemAdmin/", response_model=list[UserResponse])
def get_all_system_admin(db_session: Session = Depends(get_db)):
    return UserModel.get_All_System_Admin(db_session)


@users_router.post("/users/updateUserRole/", status_code=status.HTTP_204_NO_CONTENT)
def update_user_role(payload: UpdateUserRoleBody, db_session: Session = Depends(get_db)):
    UserModel.update_user_role(db_session, payload.userId, payload.userRole)


@users_router.get("/user/role/", response_model=str | None)
def get_user_role(params: Annotated[UserIdQuery, Query()], db_session: Session = Depends(get_db)):
    if UserModel.get_user_for_uuid(db_session, params.userId) is None:
        raise UserNotFoundException(params.userId)
    return UserModel.get_user_role_for_id(params.userId, db_session)


@users_router.get("/roles/all/", response_model=list[RoleResponse])
def get_roles(
    role: str = Depends(require_role("Admin", "System Admin", "Project Admin")),
    db_session: Session = Depends(get_db),
):
    return Role.get_all_roles(db_session)


# ---------------------------------------------------------------- users and projects
@users_router.post("/users/updateUserProjects/", status_code=status.HTTP_204_NO_CONTENT)
def update_user_projects(payload: UpdateUserProjectsBody, db_session: Session = Depends(get_db)):
    UsersProjects.update_user_projects(db_session, payload.userId, payload.projectsId)


@users_router.get("/user/projects/", response_model=list[str])
def get_user_project_set(
    params: Annotated[UserIdQuery, Query()],
    db_session: Session = Depends(get_db),
):
    user = UserModel.get_user_for_uuid(db_session, params.userId)
    if not user:
        raise UserNotFoundException(params.userId)
    return UsersProjects.get_user_projects(db_session, user.id)


@users_router.get("/user/projectsDetail/", response_model=list[ProjectDetailResponse])
def get_user_projects_detail(
    params: Annotated[UserIdQuery, Query()],
    db_session: Session = Depends(get_db),
):
    user = UserModel.get_user_for_uuid(db_session, params.userId)
    if not user:
        raise UserNotFoundException(params.userId)
    return UsersProjects.get_user_projects_detail(db_session, user.id)


@users_router.get("/project/usersDetail/", response_model=list[UserResponse])
def get_project_users_detail(
    params: Annotated[ProjectIdsQuery, Query()], db_session: Session = Depends(get_db)
):
    project_uuid = params.projectId[0]
    project_id = ProjectModel.get_project_id_for_uuid(db_session, project_uuid)
    if not project_id:
        raise ProjectNotFoundException(project_uuid)
    return UsersProjects.get_project_users(db_session, project_id)


@users_router.post("/project/unregisterUser/", status_code=status.HTTP_204_NO_CONTENT)
def delete_user_from_project(
    params: Annotated[ProjectUserQuery, Query()], db_session: Session = Depends(get_db)
):
    UsersProjects.delete_user_from_project(db_session, params.projectUuid, params.userUuid)


@users_router.post("/project/addUser/", status_code=status.HTTP_204_NO_CONTENT)
def add_user_to_project(
    params: Annotated[ProjectUserQuery, Query()], db_session: Session = Depends(get_db)
):
    UsersProjects.add_user_to_project(db_session, params.projectUuid, params.userUuid)
