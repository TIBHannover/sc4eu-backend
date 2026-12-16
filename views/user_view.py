from typing import Annotated, Optional

from extensions import get_db
from fastapi import APIRouter, Depends, HTTPException, Query
from models import ProjectModel, Role, UserModel, UsersProjects
from models.user_model import OAUTH_AUTH_TYPES
from schemas.users import (
    AcceptTermsBody,
    ChangePasswordBody,
    EmailExistsBody,
    EmailQuery,
    LoginBody,
    ProfileQuery,
    ProjectIdsQuery,
    ProjectUserQuery,
    RegisterBody,
    RoleResponse,
    SetNewPasswordBody,
    UpdateUserProjectsBody,
    UpdateUserRoleBody,
    UserAuthQuery,
    UserIdBody,
    UserIdQuery,
    UserResponse,
    VerifyEmailBody,
)
from sqlalchemy.orm import Session

users_router = APIRouter(tags=["users"])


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

TERMS_NOT_ACCEPTED = "The terms and conditions must be accepted"

AUTH_GITHUB = "AUTH_GITHUB"
AUTH_LOCAL = "AUTH_LOCAL"
AUTH_TOKEN = "AUTH_TOKEN"
AUTH_GITLAB = "AUTH_GITLAB"
AUTH_GOOGLE = "AUTH_GOOGLE"
AUTH_SAP = "AUTH_SAP"
AUTH_LINKEDIN = "AUTH_LINKEDIN"

@users_router.post("/users/register/")
def register_user(payload: RegisterBody, db_session: Session = Depends(get_db)):
    if payload.auth_type == AUTH_LOCAL:
        return UserModel.create_user_from_email(db_session, payload)
    if payload.auth_type in OAUTH_AUTH_TYPES:
        return UserModel.create_user_oauth(db_session, payload)        
    return {"task": "create user", "success": False, "error": "Invalid Parameters"}


@users_router.post("/users/login/")
def user_login(payload: LoginBody, db_session: Session = Depends(get_db)):
    if payload.auth_type == "AUTH_LOCAL":
        return UserModel.find_or_login_user(
            db_session,
            {
                "email": payload.username,
                "auth_type": payload.auth_type,
                "passwd": payload.password,
            },
        )

    if payload.auth_type == "AUTH_TOKEN":
        return UserModel.find_or_login_user(db_session, {"token": payload.token})

    if payload.auth_type in OAUTH_AUTH_TYPES:
        return UserModel.login_oauth_user(db_session, payload.email)

    return None


@users_router.post("/users/request_deletion/")
def users_request_deletion(
    payload: UserIdBody, db_session: Session = Depends(get_db)
):
    return UserModel.request_deletion(db_session, payload.userId)


@users_router.post("/users/accept_terms/")
def users_accept_terms(payload: AcceptTermsBody, db_session: Session = Depends(get_db)):
    return UserModel.accept_terms(db_session, payload.user_id, payload.terms_version)


@users_router.get("/users/delete/")
def users_delete(
    params: Annotated[UserIdQuery, Query()],
    db_session: Session = Depends(get_db),
):
    return UserModel.delete_user(db_session, params.userId)


@users_router.get("/users/header/")
def users_header(
    params: Annotated[UserAuthQuery, Query()],
    db_session: Session = Depends(get_db),
):
    return UserModel.get_header_info_for_user(db_session, params.userId, params.token)


@users_router.get("/admin/dashboard/", response_model=list[UserResponse])
def admin_dashboard(
    role: str = Depends(require_role("Admin", "System Admin", "Project Admin")),
    db_session: Session = Depends(get_db),
):
    users = UserModel.get_all_users_for_dashboard(db_session)
    if not users:
        raise HTTPException(status_code=500, detail="Something went wrong")
    return users


@users_router.get("/users/viewProfile/")
def view_profile(
    params: Annotated[ProfileQuery, Query()], db_session: Session = Depends(get_db)
):
    return UserModel.get_profile_info(db_session, params.userId, params.token)


@users_router.post("/users/viewProfile/")
def view_profile_post(
    params: Annotated[UserAuthQuery, Query()],
    db_session: Session = Depends(get_db),
):
    return UserModel.update_user_settings(db_session, params.userId, params.token)


@users_router.post("/users/updatePassword/")
def update_user_password(
    params: Annotated[UserIdQuery, Query()],
    payload: ChangePasswordBody,
    db_session: Session = Depends(get_db),
):
    if not UserModel.verify_user_password(
        db_session, params.userId, payload.currentPassword
    ):
        raise HTTPException(status_code=403, detail="Wrong current password provided")

    result = UserModel.update_password(db_session, params.userId, payload.newPassword)

    if result["success"]:
        return result
    if result["reason"] == "User not found":
        raise HTTPException(status_code=404, detail=result)
    raise HTTPException(status_code=500, detail=result)


@users_router.post("/users/updateUserRole/")
def update_user_role(payload: UpdateUserRoleBody, db_session: Session = Depends(get_db)):
    return UserModel.update_user_role(db_session, payload.userId, payload.userRole)


@users_router.get("/user/role/")
def get_user_role(
    params: Annotated[UserIdQuery, Query()], db_session: Session = Depends(get_db)
):
    return UserModel.get_user_role_for_id(params.userId, db_session)


@users_router.get("/roles/all/", response_model=Optional[list[RoleResponse]])
def get_roles(
    role: str = Depends(require_role("Admin", "System Admin", "Project Admin")),
    db_session: Session = Depends(get_db),
):
    return Role.get_all_roles(db_session) or []


@users_router.post("/users/updateUserProjects/")
def update_user_projects(
    payload: UpdateUserProjectsBody, db_session: Session = Depends(get_db)
):
    return UsersProjects.update_user_projects(
        db_session, payload.userId, payload.projectsId
    )


@users_router.get("/user/projects/")
def get_user_project_set(
    params: Annotated[UserIdQuery, Query()],
    db_session: Session = Depends(get_db),
):
    user = UserModel.get_user_for_uuid(db_session, params.userId)
    if not user:
        return {"error": "No projects found for the user"}
    return UsersProjects.get_user_projects(db_session, user.id)


@users_router.get("/user/projectsDetail/")
def get_user_projects_detail(
    params: Annotated[UserIdQuery, Query()],
    db_session: Session = Depends(get_db),
):
    user = UserModel.get_user_for_uuid(db_session, params.userId)
    if not user:
        return {"error": "No projects found for the user"}
    return UsersProjects.get_user_projects_detail(db_session, user.id)


@users_router.get("/project/usersDetail/")
def get_project_users_detail(
    params: Annotated[ProjectIdsQuery, Query()], db_session: Session = Depends(get_db)
):
    project_id = ProjectModel.get_project_id_for_uuid(db_session, params.projectId[0])
    if not project_id:
        return {"error": "No projects found for the user"}
    return UsersProjects.get_project_users(db_session, project_id)


@users_router.post("/users/edit_email_valid/")
def edit_user_email_valid(payload: VerifyEmailBody, db_session: Session = Depends(get_db)):
    UserModel.edit_email_valid(db_session, payload.uuid)
    return {"result": True, "Edit": "successful"}


@users_router.post("/users/email_exists/")
def email_exists(payload: EmailExistsBody, db_session: Session = Depends(get_db)):
    return UserModel.is_email_exists(db_session, payload.email_address)


@users_router.post("/users/set_new_password/")
def set_new_password(
    payload: SetNewPasswordBody, db_session: Session = Depends(get_db)
):
    result = UserModel.update_password(db_session, payload.user_id, payload.password)
    if result["success"]:
        return result
    if result["reason"] == "User not found":
        raise HTTPException(status_code=404, detail=result)
    raise HTTPException(status_code=500, detail=result)


@users_router.get("/users/all/", response_model=list[UserResponse])
def get_users_all(db_session: Session = Depends(get_db)):
    users = UserModel.get_all_users_for_dashboard(db_session)
    if not users:
        raise HTTPException(status_code=500, detail="Something went wrong")
    return users


@users_router.get("/project/unregisterUser/")
def delete_user_from_project(
    params: Annotated[ProjectUserQuery, Query()], db_session: Session = Depends(get_db)
):
    return UsersProjects.delete_user_from_project(
        db_session, params.projectUuid, params.userUuid
    )


@users_router.get("/user/doesUserExist/")
def is_email_exist(
    params: Annotated[EmailQuery, Query()], db_session: Session = Depends(get_db)
):
    return UserModel.is_email_exists(db_session, params.emailId)


@users_router.get("/project/addUser/")
def add_user_to_project(
    params: Annotated[ProjectUserQuery, Query()], db_session: Session = Depends(get_db)
):
    return UsersProjects.add_user_to_project(
        db_session, params.projectUuid, params.userUuid
    )


@users_router.get("/users/getAllSystemAdmin/", response_model=list[UserResponse])
def get_all_system_admin(db_session: Session = Depends(get_db)):
    admins = UserModel.get_All_System_Admin(db_session)
    if not admins:
        raise HTTPException(status_code=500, detail="Something went wrong")
    return admins    