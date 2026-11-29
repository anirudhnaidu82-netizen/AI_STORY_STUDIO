from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.chapter import Chapter
from app.models.project import Project
from app.schemas.chapter import ChapterCreate, ChapterUpdate


def require_project(db: Session, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    return project


def list_chapters(db: Session, project_id: int) -> list[Chapter]:
    require_project(db, project_id)
    return (
        db.query(Chapter)
        .filter(Chapter.project_id == project_id)
        .order_by(Chapter.position, Chapter.id)
        .all()
    )


def create_chapter(db: Session, project_id: int, payload: ChapterCreate) -> Chapter:
    require_project(db, project_id)
    last_position = (
        db.query(func.max(Chapter.position))
        .filter(Chapter.project_id == project_id)
        .scalar()
    ) or 0
    chapter = Chapter(
        project_id=project_id,
        title=payload.title,
        content=payload.content,
        position=last_position + 1,
    )
    db.add(chapter)
    db.commit()
    db.refresh(chapter)
    return chapter


def update_chapter(
    db: Session,
    project_id: int,
    chapter_id: int,
    payload: ChapterUpdate,
) -> Chapter:
    chapter = (
        db.query(Chapter)
        .filter(Chapter.id == chapter_id, Chapter.project_id == project_id)
        .first()
    )
    if chapter is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chapter not found.")

    chapter.title = payload.title
    chapter.content = payload.content
    db.commit()
    db.refresh(chapter)
    return chapter


def delete_chapter(db: Session, project_id: int, chapter_id: int) -> None:
    chapter = (
        db.query(Chapter)
        .filter(Chapter.id == chapter_id, Chapter.project_id == project_id)
        .first()
    )
    if chapter is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chapter not found.")
    db.delete(chapter)
    db.commit()
