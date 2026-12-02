from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.ordering import OrderRequest
from app.schemas.outline_beat import (
    OutlineBeatCreate,
    OutlineBeatResponse,
    OutlineBeatUpdate,
)
from app.services.outline_service import (
    create_beat,
    delete_beat,
    list_beats,
    reorder_beats,
    update_beat,
)

router = APIRouter(
    prefix="/api/projects/{project_id}/chapters/{chapter_id}/outline-beats",
    tags=["outline beats"],
)


@router.get("", response_model=list[OutlineBeatResponse])
def read_beats(project_id: int, chapter_id: int, db: Session = Depends(get_db)):
    return list_beats(db, project_id, chapter_id)


@router.post("", response_model=OutlineBeatResponse, status_code=status.HTTP_201_CREATED)
def add_beat(
    project_id: int,
    chapter_id: int,
    payload: OutlineBeatCreate,
    db: Session = Depends(get_db),
):
    return create_beat(db, project_id, chapter_id, payload)


@router.put("/{beat_id}", response_model=OutlineBeatResponse)
def edit_beat(
    project_id: int,
    chapter_id: int,
    beat_id: int,
    payload: OutlineBeatUpdate,
    db: Session = Depends(get_db),
):
    return update_beat(db, project_id, chapter_id, beat_id, payload)


@router.patch("/order", response_model=list[OutlineBeatResponse])
def change_beat_order(
    project_id: int,
    chapter_id: int,
    payload: OrderRequest,
    db: Session = Depends(get_db),
):
    return reorder_beats(db, project_id, chapter_id, payload.ordered_ids)


@router.delete("/{beat_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_beat(
    project_id: int,
    chapter_id: int,
    beat_id: int,
    db: Session = Depends(get_db),
):
    delete_beat(db, project_id, chapter_id, beat_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
