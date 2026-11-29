from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.chapter import ChapterCreate, ChapterResponse, ChapterUpdate
from app.services.chapter_service import create_chapter, delete_chapter, list_chapters, update_chapter

router = APIRouter(prefix="/api/projects/{project_id}/chapters", tags=["chapters"])


@router.get("", response_model=list[ChapterResponse])
def read_chapters(project_id: int, db: Session = Depends(get_db)):
    return list_chapters(db, project_id)


@router.post("", response_model=ChapterResponse, status_code=status.HTTP_201_CREATED)
def add_chapter(project_id: int, payload: ChapterCreate, db: Session = Depends(get_db)):
    return create_chapter(db, project_id, payload)


@router.put("/{chapter_id}", response_model=ChapterResponse)
def edit_chapter(
    project_id: int,
    chapter_id: int,
    payload: ChapterUpdate,
    db: Session = Depends(get_db),
):
    return update_chapter(db, project_id, chapter_id, payload)


@router.delete("/{chapter_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_chapter(project_id: int, chapter_id: int, db: Session = Depends(get_db)):
    delete_chapter(db, project_id, chapter_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
