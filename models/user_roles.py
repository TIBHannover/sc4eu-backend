from extensions import Base
from sqlalchemy import Column, ForeignKey, Integer

from models.enums.user_role import UserRole


class UsersRoles(Base):
    __tablename__ = 'sc3_users_roles'
    id = Column(Integer(), primary_key=True)
    user_id = Column(Integer(), ForeignKey('sc3_user_model.hash_id', ondelete='CASCADE'))
    role_id = Column(Integer(), ForeignKey('sc3_role_model.id', ondelete='CASCADE'))

    @classmethod
    def delete_user_role(cls, db_session, user_id):
        user_role_to_delete_exists = db_session.query(UsersRoles).filter_by(user_id=user_id).first() is not None

        if user_role_to_delete_exists:
            to_delete_entry = db_session.query(UsersRoles).filter_by(user_id=user_id).first()
            db_session.delete(to_delete_entry)
            db_session.commit()

    @classmethod
    def get_user_role(self, db_session, user_id):
        user_role_exists = db_session.query(UsersRoles).filter_by(user_id=user_id).first() is not None
        if user_role_exists:
            the_entry = db_session.query(UsersRoles).filter_by(user_id=user_id).first()
            return the_entry.role_id

    @classmethod
    def update_user_role(cls, db_session, user_id, user_role):
        user_role_to_update_exists = db_session.query(UsersRoles).filter_by(user_id=user_id).first() is not None
        if user_role_to_update_exists:
            to_update_entry = db_session.query(UsersRoles).filter_by(user_id=user_id).first()
            to_update_entry.role_id = user_role
            db_session.commit()

    @classmethod
    def update_user_role_by_enum(cls, db_session, user_id, user_role: UserRole):
        if not UserRole.is_valid(user_role.value):
            return False