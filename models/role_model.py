from extensions import Base
from sqlalchemy import Column, Integer, String


# Define the Role data-model
class Role(Base):
    __tablename__ = 'sc3_role_model'
    id = Column('id', Integer(), primary_key=True)
    name = Column('name', String(50), unique=True)

    def __init__(self, role_name):
        self.name = role_name

    @classmethod
    def role_exists(cls, db_session, role_name):
        role = db_session.query(cls).filter_by(name=role_name).first()
        if role:
            return True
        else:
            return False

    @classmethod
    def get_all_roles(cls, db_session):
        return db_session.query(Role).order_by(Role.name).all()

    @classmethod
    def create_role(cls, db_session, role_name):
        # role exists?
        if not cls.role_exists(db_session, role_name):
            new_role = cls(role_name=role_name)
            db_session.add(new_role)
            db_session.commit()

    @classmethod
    def initialize(cls, db_session):
        Role.create_role(db_session, "Public User")
        Role.create_role(db_session, "Member")
        Role.create_role(db_session, "System Admin")
        Role.create_role(db_session, "Project Admin")


