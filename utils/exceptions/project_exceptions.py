from fastapi import HTTPException, status


class ProjectNotFoundException(HTTPException):
    def __init__(self, project_uuid: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_uuid} not found",
        )


class ProjectAlreadyExistsException(HTTPException):
    def __init__(self, name: str):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Project with name '{name}' already exists, please use another name",
        )


class UserAlreadyInProjectException(HTTPException):
    def __init__(self, user_uuid: str, project_uuid: str):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"User {user_uuid} is already a member of project {project_uuid}",
        )


class UserNotInProjectException(HTTPException):
    def __init__(self, user_uuid: str, project_uuid: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_uuid} is not a member of project {project_uuid}",
        )
