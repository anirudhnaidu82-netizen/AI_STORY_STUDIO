from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectUpdate
from app.services.project_service import create_project, get_project, list_projects, update_project

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.get("", response_model=list[ProjectResponse])
def read_projects(db: Session = Depends(get_db)):
    return list_projects(db)


@router.post("", response_model=ProjectResponse, status_code=201)
def add_project(payload: ProjectCreate, db: Session = Depends(get_db)):
    return create_project(db, payload)


@router.get("/{project_id}", response_model=ProjectResponse)
def read_project(project_id: int, db: Session = Depends(get_db)):
    return get_project(db, project_id)


@router.put("/{project_id}", response_model=ProjectResponse)
def edit_project(project_id: int, payload: ProjectUpdate, db: Session = Depends(get_db)):
    return update_project(db, project_id, payload)
