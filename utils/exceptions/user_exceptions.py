from fastapi import HTTPException, status


class UserNotFoundException(HTTPException):
    def __init__(self, user_identifier):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_identifier} not found",
        )


class RoleNotFoundException(HTTPException):
    def __init__(self, role_id):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role {role_id} not found",
        )
