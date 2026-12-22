from extensions import Base
from sqlalchemy import Column, ForeignKey, Integer
from sqlalchemy.exc import SQLAlchemyError

from .project_model import ProjectModel
from .user_model import UserModel
from utils.exceptions.project_exceptions import (
    ProjectNotFoundException,
    UserAlreadyInProjectException,
    UserNotInProjectException,
)
from utils.exceptions.user_exceptions import UserNotFoundException


class UsersProjects(Base):
    __tablename__ = "sc3_users_projects"
    id = Column(Integer(), primary_key=True)
    user_id = Column(
        Integer(), ForeignKey("sc3_user_model.hash_id", ondelete="CASCADE")
    )
    project_id = Column(
        Integer(), ForeignKey("projects_table.hash_id", ondelete="CASCADE")
    )

    @classmethod
    def delete_project_user(cls, db_session, project_id, user_id):
        entry = db_session.query(UsersProjects).filter_by(project_id=project_id, user_id=user_id).first()
        if entry is None:
            return False
        db_session.delete(entry)
        db_session.commit()
        return True

    @classmethod
    def add_user_project(cls, db_session, user_id, project_id):
        new_entry = UsersProjects()
        new_entry.user_id = user_id
        new_entry.project_id = project_id
        try:
            db_session.add(new_entry)
            db_session.commit()
        except SQLAlchemyError:
            db_session.rollback()
            raise
        return new_entry

    # Replaces all projects of the user with the given list
    @classmethod
    def update_user_projects(cls, db_session, user_uuid, projects_uuid):
        user = UserModel.get_user_for_uuid(db_session, user_uuid)
        if not user:
            raise UserNotFoundException(user_uuid)

        # resolve all projects first: nothing is changed if one of them does not exist
        project_ids = []
        for project_uuid in projects_uuid or []:
            project_id = ProjectModel.get_project_id_for_uuid(db_session, project_uuid)
            if project_id is None:
                raise ProjectNotFoundException(project_uuid)
            project_ids.append(project_id)

        try:
            db_session.query(UsersProjects).filter_by(user_id=user.id).delete()
            for project_id in set(project_ids):
                db_session.add(UsersProjects(user_id=user.id, project_id=project_id))
            db_session.commit()
        except SQLAlchemyError:
            db_session.rollback()
            raise

    @classmethod
    def get_user_projects(cls, db_session, user_id):
        projects = []
        user_all_projects = (
            db_session.query(UsersProjects).filter_by(user_id=user_id).all()
        )
        if user_all_projects:
            for user_project in user_all_projects:
                project_uuid = ProjectModel.get_project_by_id(db_session,
                    user_project.project_id
                ).uuid
                projects.append(project_uuid)
        return projects

    @classmethod
    def get_user_projects_detail(cls, db_session, user_id):
        projectsDetail = []
        user_all_projects = (
            db_session.query(UsersProjects).filter_by(user_id=user_id).all()
        )
        if user_all_projects:
            for user_project in user_all_projects:
                project = ProjectModel.get_project_detail_by_id(db_session, user_project.project_id)
                if project:
                    projectsDetail.append(project)
        return projectsDetail

    @classmethod
    def get_project_users(cls, db_session, project_id):
        users = []
        projects_all_users = (
            db_session.query(UsersProjects).filter_by(project_id=project_id).all()
        )
        if projects_all_users:
            for project_user in projects_all_users:
                user = UserModel.get_user_detail_by_id(
                    db_session, project_user.user_id
                )
                if user:
                    users.append(user)
        return users

    @classmethod
    def delete_user_from_project(cls, db_session, project_uuid, user_uuid):
        user = UserModel.get_user_for_uuid(db_session, user_uuid)
        if not user:
            raise UserNotFoundException(user_uuid)
        project_id = ProjectModel.get_project_id_for_uuid(db_session, project_uuid)
        if project_id is None:
            raise ProjectNotFoundException(project_uuid)
        if not cls.delete_project_user(db_session, project_id, user.id):
            raise UserNotInProjectException(user_uuid, project_uuid)

    @classmethod
    def add_user_to_project(cls, db_session, project_uuid, user_uuid):
        user = UserModel.get_user_for_uuid(db_session, user_uuid)
        if not user:
            raise UserNotFoundException(user_uuid)
        project_id = ProjectModel.get_project_id_for_uuid(db_session, project_uuid)
        if project_id is None:
            raise ProjectNotFoundException(project_uuid)

        already_member = (
            db_session.query(UsersProjects).filter_by(project_id=project_id, user_id=user.id).first() is not None
        )
        if already_member:
            raise UserAlreadyInProjectException(user_uuid, project_uuid)
        cls.add_user_project(db_session, user.id, project_id)
