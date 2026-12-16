# Backend Database
The backend is a FastAPI service (port 5050) with a postgres database.

The database schema is not yet fully designed, thus we need to do some preparations before we can start the service.

# Preparations 

## Create or Adjust the .env file
We have the .env.example file which you can use to create the .env file
The .env file initializes environment variable for the service, such as the port the application is running on and 
the postgres variables.

You can use the provided script `initalizeEnv.sh` which will make a copy ot the .env.example as .env file (it checks if the file exisits, if so no copy will be made)

We have two modes when we want to work with this service

1) containerized: running `docker-compose up -d` which will use the container name and setup the database uri
2) local : This is intended to be used as development environment. running `python3 app_fastapi_factory.py` will launch the service on the local machine. 

## Database preparation
The database schema is managed with Alembic (`_migrations/`). The tables are updated automatically
when the container starts (`alembic -c _migrations/alembic.ini upgrade head`).

To run the migrations by hand, a postgres instance needs to be running:
`docker-compose up -d postgres_sc3_backend`

Then (from the `backend` folder, with `CONTAINERIZED=False` in `.env` so that the database is reached on localhost):

- apply all migrations: `alembic -c _migrations/alembic.ini upgrade head`
- create a new migration after changing a model: `alembic -c _migrations/alembic.ini revision --autogenerate -m "message"`

# Starting service

a) containerized: `docker-compose up -d` uses the container name and sets up the database uri.

<b> Make sure the `CONTAINERIZED` flag is set to True </b>

The docker image has to be rebuilt after changing the schema of the db: the `_migrations` folder is copied into the image
and applied on start.

b) local: intended as development environment. `python3 app_fastapi_factory.py` launches the service on the local machine
(host and port come from `FASTAPI_HOST` and `FASTAPI_PORT`).

<b> Make sure the `CONTAINERIZED` flag is set to False </b>


# Setting up local development

1) Clone this git repo.
2) run `sh initializeEnv.sh`
-> this will create the .env file
3) run `docker-compose up -d postgres_sc3_backend` -> this will initialize the postgres process for the database
4) run `alembic -c _migrations/alembic.ini upgrade head`
5) run `python3 app_fastapi_factory.py`

Now you should be able to open your browser at http://localhost:5050/ and see just a message "Ontology Data Infrastructure".
The interactive API documentation is at http://localhost:5050/docs.
