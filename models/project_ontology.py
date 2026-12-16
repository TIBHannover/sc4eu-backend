from uuid import uuid4

from extensions import Base
from sqlalchemy import Column, ForeignKey, Integer

from .ontology_archive_model import OntologyArchiveModel
from .ontology_indexing_model import OntologyIndexingModel


class ProjectOntology(Base):
    __tablename__ = 'sc3_project_ontologies'
    id = Column(Integer(), primary_key=True)
    project_id = Column(Integer(), ForeignKey('projects_table.hash_id', ondelete='CASCADE'))
    ontology_id = Column(Integer(), ForeignKey('ontology_indexing_table.hash_id', ondelete='CASCADE'))


# TODO: a method here to add project ontology pairs?
