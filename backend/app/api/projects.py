from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.project import ProjectCreate, ProjectResponse
from app.services.project_service import create_project, list_projects

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.get("", response_model=list[ProjectResponse])
def read_projects(db: Session = Depends(get_db)):
    return list_projects(db)


@router.post("", response_model=ProjectResponse, status_code=201)
def add_project(payload: ProjectCreate, db: Session = Depends(get_db)):
    return create_project(db, payload)
