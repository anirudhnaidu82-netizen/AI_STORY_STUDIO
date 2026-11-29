from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.api.health import router as health_router
from app.api.chapters import router as chapters_router
from app.api.projects import router as projects_router
from app.core.database import Base, engine
from app.models.project import Project  # noqa: F401
from app.models.chapter import Chapter  # noqa: F401


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="AI Story Studio", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(projects_router)
app.include_router(chapters_router)

# Ensure the schema exists when the module is imported by test clients.
Base.metadata.create_all(bind=engine)
