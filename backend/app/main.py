from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.api.health import router as health_router
from app.api.chapters import router as chapters_router
from app.api.characters import router as characters_router
from app.api.outlines import router as outlines_router
from app.api.projects import router as projects_router
from app.api.scenes import router as scenes_router
from app.api.screenplay import router as screenplay_router
from app.api.rendering import router as rendering_router
from app.api.episode_production import router as episode_production_router
from app.core.database import Base, engine
from app.models.project import Project  # noqa: F401
from app.models.chapter import Chapter  # noqa: F401
from app.models.character import Character  # noqa: F401
from app.models.outline_beat import OutlineBeat  # noqa: F401
from app.models.scene import Scene, scene_characters  # noqa: F401
from app.models.screenplay_entry import ScreenplayEntry  # noqa: F401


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
app.include_router(characters_router)
app.include_router(outlines_router)
app.include_router(scenes_router)
app.include_router(screenplay_router)
app.include_router(rendering_router)
app.include_router(episode_production_router)

# Ensure the schema exists when the module is imported by test clients.
Base.metadata.create_all(bind=engine)
