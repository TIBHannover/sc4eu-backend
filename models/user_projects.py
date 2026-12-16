from extensions import Base
from sqlalchemy import Column, ForeignKey, Integer
from sqlalchemy.exc import SQLAlchemyError

from .project_model import ProjectModel
from .user_model import UserModel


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
    def delete_user_project(cls, db_session, user_id):
        user_project_to_delete_exists = (
            db_session.query(UsersProjects).filter_by(user_id=user_id).first()
            is not None
        )

        if user_project_to_delete_exists:
            to_delete_entries = (
                db_session.query(UsersProjects).filter_by(user_id=user_id).all()
            )

            for delete_entry in to_delete_entries:
                db_session.delete(delete_entry)
                db_session.commit()
                return True
            return False
        return True

    @classmethod
    def delete_project_user(cls, db_session, project_id, user_id):

        project_user_to_delete_exists = (
            db_session.query(UsersProjects)
            .filter_by(project_id=project_id, user_id=user_id)
            .first()
            is not None
        )

        if project_user_to_delete_exists:
            to_delete_entry = (
                db_session.query(UsersProjects)
                .filter_by(project_id=project_id, user_id=user_id)
                .first()
            )
            db_session.delete(to_delete_entry)
            db_session.commit()
            return True
        return False

    @classmethod
    def delete_user_projects(cls, db_session, user_id):
        res = {"success": True}
        result = cls.delete_user_project(db_session, user_id)
        if not result:
            return False
        return res

    @classmethod
    def add_user_project(cls, db_session, user_id, project_id):
        new_entry = UsersProjects()
        new_entry.user_id = user_id
        new_entry.project_id = project_id
        try:
            db_session.add(new_entry)
            db_session.commit()
        except SQLAlchemyError as e:
            return False
        return True

    @classmethod
    def add_user_projects(cls, db_session, user_id, projects_uuid):
        res = {"success": True}
        for project_uuid in projects_uuid:
            project_id = ProjectModel.get_project_id_for_uuid(db_session, project_uuid)
            user_project_to_add_does_not_exists = (
                db_session.query(UsersProjects)
                .filter_by(user_id=user_id, project_id=project_id)
                .first()
                is None
            )
            if user_project_to_add_does_not_exists:
                result = cls.add_user_project(db_session, user_id, project_id)
                if not result:
                    return False
        return res

    # This method first delete all existing user projects and then
    # it adds the new list. Maybe Not the Most efficient way, so make it more efficient
    @classmethod
    def update_user_projects(cls, db_session, user_uuid, projects_id):
        res = {"success": True}
        user = db_session.query(UserModel).get_user_for_uuid(user_uuid)
        if not user:
            return {
                "success": False,
                "error": f"Not user found by {user_uuid}",
            }
        # Get all projects for this user_id
        user_all_projects = (
            db_session.query(UsersProjects).filter_by(user_id=user.id).all()
        )

        # if user_all_projects is empty, Nothing to delete
        if user_all_projects:
            res = cls.delete_user_projects(db_session, user.id)
            if not res:
                return {
                    "success": False,
                    "error": "Something went wrong while updating user projects",
                }

        # if project_id is null nothing to add
        if projects_id:
            res = cls.add_user_projects(db_session, user.id, projects_id)
            if not res:
                return {
                    "success": False,
                    "error": "Something went wrong while updating user projects",
                }
        return res

    # This method update all projects for all modified users
    # This method may not be used for now. Maybe in future if we want to do batch update
    @classmethod
    def update_users_projects(cls, db_session, users_id, projects_id):
        res = False
        for user_id in users_id:
            # Get all projects for this user_id
            res = cls.update_user_projects(db_session, user_id, projects_id)
        return res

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
                user = db_session.query(UserModel).get_user_detail_by_id(
                    project_user.user_id
                )
                users.append(user)
        return users

    @classmethod
    def delete_user_from_project(cls, db_session, project_uuid, user_uuid):
        user = db_session.query(UserModel).get_user_for_uuid(user_uuid)
        if not user:
            return {
                "success": False,
                "error": f"Not user found by {user_uuid}",
            }
        projectId = ProjectModel.get_project_id_for_uuid(db_session, project_uuid)
        res = cls.delete_project_user(db_session, projectId, user.id)
        return {"result": res}

    @classmethod
    def add_user_to_project(cls, db_session, project_uuid, user_uuid):
        user = db_session.query(UserModel).get_user_for_uuid(user_uuid)
        if not user:
            return {
                "success": False,
                "error": f"Not user found by {user_uuid}",
            }
        projectId = ProjectModel.get_project_id_for_uuid(db_session, project_uuid)

        project_user_not_exists = (
            db_session.query(UsersProjects)
            .filter_by(project_id=projectId, user_id=user.id)
            .first()
            is None
        )
        if project_user_not_exists:
            res = cls.add_user_project(db_session, user.id, projectId)
            return {"result": res}
