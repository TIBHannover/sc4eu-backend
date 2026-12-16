import os
from contextlib import asynccontextmanager

from errors import ApiError
from extensions import Base, SessionLocal, engine
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from models import OntologyIndexingModel, ProjectModel, Role, UserModel
from views import routers


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once on startup (was the __main__ block of app.py): tables and default data
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        Role.initialize(session)
        UserModel.initialize_admin_user(session)
        ProjectModel.initializeDefaultProject(session)
        OntologyIndexingModel.initializeDefaultData(session)
        session.commit()
    yield


fastapi_app = FastAPI(title="Ontology Data Infrastructure", lifespan=lifespan)
for router in routers:
    fastapi_app.include_router(router)


@fastapi_app.exception_handler(ApiError)
async def api_error_handler(request: Request, exc: ApiError):
    return JSONResponse(status_code=exc.status, content=exc.to_dict())


@fastapi_app.get("/")
def index():
    return "Ontology Data Infrastructure"


@fastapi_app.get("/fastapi")
def health():
    return {"status": "FastAPI running locally"}


HOST = os.environ.get("FASTAPI_HOST", "0.0.0.0")
PORT = os.environ.get("FASTAPI_PORT")

if PORT is None:
    raise ValueError("FASTAPI_PORT environment variable is required")

# Only run the server when this file is executed directly
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(fastapi_app, host=HOST, port=int(PORT))
