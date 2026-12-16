from extensions import get_db
from fastapi import Depends, HTTPException
from models import UserModel
from sqlalchemy.orm import Session


def require_role(*allowed_roles: str):
    """
    Dependency factory: the user given by the `userId` query parameter must have one of the roles.

        @router.get("/x/")
        def x(role: str = Depends(require_role("System Admin"))): ...
    """

    def checker(
        userId: str,
        db_session: Session = Depends(get_db),
    ):
        role = UserModel.get_user_role_for_id(userId, db_session=db_session)
        if role not in allowed_roles:
            raise HTTPException(status_code=403, detail="Role not match")
        return role

    return checker
