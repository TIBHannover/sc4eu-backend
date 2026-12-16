from extensions import Base
from sqlalchemy import Column, Integer, PickleType, String

from ._base import ModelMixin


class OntologyArchiveModel(Base, ModelMixin):
    __tablename__ = 'ontology_archive_table'

    id = Column('hash_id', Integer, primary_key=True, unique=True)
    uuid_entry = Column('uuid_entry', String)
    name = Column('ontology_name', String)
    lookup_type = Column('ontology_lookup_type', String)
    access_type = Column('ontology_access_type', String)
    lookup_path = Column('ontology_lookup_path', String)
    # using database entries for now.
    ontology_data = Column('ontology_data', String)
    ontology_git_data = Column('ontology_git_data', PickleType)

    # access_rights = Column('ontology_lookup_path', String)
    # we need some mechanism to determine who can access it (persons / groups)

    def __init__(self, name, lookup_type, access_type, lookup_path, uuid_entry, ontology_data, ontology_git_data):
        self.name = name
        self.ontology_lookup_type = lookup_type
        self.ontology_access_type = access_type
        self.ontology_lookup_path = lookup_path
        self.uuid_entry = uuid_entry
        self.ontology_data = ontology_data
        self.ontology_git_data = ontology_git_data

    @classmethod
    def create_new_ontology_data_entry(cls, db_session, name, lookup_type, access_type, path_to_data, uuid_entry, content,
                                       ontology_git_data):
        if lookup_type == 'local' and path_to_data == 'internal' and access_type == 'public' and content:
            # -- create the table entry
            new_entry = OntologyArchiveModel(name=name, lookup_type=lookup_type, access_type=access_type,
                                             lookup_path=path_to_data, uuid_entry=uuid_entry, ontology_data=content,
                                             ontology_git_data=ontology_git_data)

            db_session.add(new_entry)
            db_session.commit()
        # maybe not relevant right now , but later!
        if ((lookup_type == 'online' or lookup_type == 'online-gitlab') and access_type == "public"):
            data = cls.integrate_new_ontology_data(path_to_data)
            # we are using the db table entry to store the ontology data.
            # TODO WE need to encrypt it before adding it to the data entry.

            # -- create the table entry
            new_entry = OntologyArchiveModel(name=name, lookup_type=lookup_type, access_type=access_type,
                                             lookup_path=path_to_data, uuid_entry=uuid_entry, ontology_data=content,
                                             ontology_git_data=ontology_git_data)
            db_session.add(new_entry)
            db_session.commit()
    
    @classmethod
    def update_existing_ontology_data(cls, db_session, ontology_id, content=None, ontology_git_data=None):
        """
        Updates the ontology entry with the given ID. Only non-None fields will be updated.

        Args:
            ontology_id: The unique identifier for the ontology.
            content: New content to update.
            ontology_git_data: New Git data to update.

        Returns:
            The updated ontology object, or None if not found.
        """
        ontology_entry = db_session.query(OntologyArchiveModel).filter_by(uuid_entry=ontology_id).first()

        if not ontology_entry:
            return None

        if content is not None:
            ontology_entry.ontology_data = content
        if ontology_git_data is not None:
            ontology_entry.ontology_git_data = ontology_git_data

        if content is not None or ontology_git_data is not None:
            try:
                db_session.commit()
            except Exception:
                db_session.rollback()
                raise

        return ontology_entry
    
    @classmethod
    def integrate_new_ontology_data(cls, url):
        return "This is our data Blog, Hello Ontology"

    @classmethod
    def get_ontology_from_archive(cls, db_session, ontology_id):
        return db_session.query(OntologyArchiveModel).filter_by(uuid_entry=ontology_id).first()

    @classmethod
    def get_all_ontology_from_archive(cls, db_session, ontology_id):
        return db_session.query(OntologyArchiveModel).all()

    @classmethod
    def get_ontology_git_Data(cls, db_session, ontology_id):
        return db_session.query(OntologyArchiveModel).filter_by(uuid_entry=ontology_id).first()

    @classmethod
    def delete_ontology_byID(cls, db_session, ontology_id):
        ontology_to_delete_exists = db_session.query(OntologyArchiveModel.uuid_entry).filter_by(
            uuid_entry=ontology_id).first() is not None

        if ontology_to_delete_exists:
            to_delete_entry = db_session.query(OntologyArchiveModel).filter_by(uuid_entry=ontology_id).first()
            db_session.delete(to_delete_entry)
            db_session.commit()
