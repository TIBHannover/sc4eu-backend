import os

from dotenv import load_dotenv
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# the database settings are read from the environment (.env for local runs, docker passes them itself)
load_dotenv()

# Only used as the declarative base / metadata for the models (db.Model, db.Column).
# There is no Flask app any more: use SessionLocal / get_db for all database access.
db = SQLAlchemy()


def build_database_uri() -> str:
    """
    Explicit SQLALCHEMY_DATABASE_URI wins. Otherwise the URI is built from the POSTGRES_* variables:
    the host is "localhost" when testing or running outside of docker, the container name otherwise.
    """
    uri = os.environ.get("SQLALCHEMY_DATABASE_URI")
    testing = os.environ.get("TESTING_FLAG", "False").lower() in ("1", "true", "yes")
    if uri and not testing:
        return uri

    user = os.environ["POSTGRES_USER"]
    passwd = os.environ["POSTGRES_PASSWORD"]
    database = os.environ["POSTGRES_DB"]
    containerized = os.environ.get("CONTAINERIZED", "False") == "True"
    host = os.environ["CONTAINER_NAME"] if containerized and not testing else "localhost"
    return f"postgresql+psycopg2://{user}:{passwd}@{host}:5432/{database}"


engine = create_engine(build_database_uri())
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except:
        db.rollback()
        raise
    finally:
        db.close()
