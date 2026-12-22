from uuid import uuid4

from extensions import Base
from sqlalchemy.orm import backref, relationship
from sqlalchemy import Column, Integer, String, func

from utils.exceptions.project_exceptions import ProjectAlreadyExistsException, ProjectNotFoundException

from ._base import ModelMixin


class ProjectModel(Base, ModelMixin):
    __tablename__ = 'projects_table'

    id = Column('hash_id', Integer, primary_key=True, unique=True)
    uuid = Column('uuid', String)
    name = Column('project_name', String)
    description = Column('project_description', String)
    access_type = Column('project_accesstype', String)
    created_by = Column('created_by', String)

    # Relationships
    ontologies = relationship('OntologyIndexingModel', secondary='sc3_project_ontologies',
                                 backref=backref('projects_table', lazy='dynamic'))

    def __init__(self, name, uuid, description, access_type, created_by):
        self.name = name
        self.uuid = uuid
        self.description = description
        self.access_type = access_type
        self.created_by = created_by

    @classmethod
    def create_new_project(cls, db_session, name, description, access_type, created_by):

        if cls.is_project_name_exists(db_session, name):
            raise ProjectAlreadyExistsException(name)
        uuid_entry = uuid4()
        new_entry = ProjectModel(name=name, uuid=uuid_entry, description=description, access_type=access_type,
                                 created_by=created_by)
        # saving entry
        db_session.add(new_entry)
        db_session.commit()
        return new_entry

    @classmethod
    def edit_project(cls, db_session, uuid, name, description, access_type):
        project = db_session.query(ProjectModel).filter_by(uuid=uuid).first()
        if not project:
            raise ProjectNotFoundException(uuid)

        project.name = name
        project.description = description
        project.access_type = access_type
        db_session.commit()
        return project

    @classmethod
    def delete_project(cls, db_session, project_id):
        project = db_session.query(ProjectModel).filter_by(uuid=project_id).first()
        if not project:
            raise ProjectNotFoundException(project_id)

        db_session.delete(project)
        db_session.commit()

    @classmethod
    def get_all_projects(cls, db_session):
        return db_session.query(ProjectModel).order_by(ProjectModel.created_at).all()

    @classmethod
    def get_project_by_name(cls, db_session, project_name):
        return db_session.query(ProjectModel).filter_by(name=project_name).first()

    @classmethod
    def get_project_by_id(cls, db_session, project_id):
        return db_session.query(ProjectModel).filter_by(id=project_id).first()

    @classmethod
    def get_project_detail_by_id(cls, db_session, project_id):
        project = db_session.query(ProjectModel).filter_by(id=project_id).first()
        if project:
            projectDetailObject = {"uuid": project.uuid, "name": project.name, "description": project.description,
                                   "accessType": project.access_type, "createdBy": project.created_by}
            return projectDetailObject
        return None

    @classmethod
    def get_project_id_for_uuid(cls, db_session, uuid):
        project = db_session.query(ProjectModel).filter_by(uuid=uuid).first()
        if project is not None:
            return project.id
        return None

    @classmethod
    def initializeDefaultProject(cls, db_session):
        # test with example data first.
        project_name = "Default"

        does_exist = db_session.query(ProjectModel.name).filter_by(
            name=project_name).first() is not None

        if does_exist:
            print("Project already exists: " + project_name)
        else:
            cls.create_new_project(db_session, name=project_name, description="Default Project", access_type="Public",
                                   created_by="System Admin")

    @classmethod
    def is_project_name_exists(cls, db_session, project_name):
        does_project_name_exist = db_session.query(ProjectModel).filter(func.lower(ProjectModel.name) == project_name.lower()).first() is not None

        if does_project_name_exist:
            return True

