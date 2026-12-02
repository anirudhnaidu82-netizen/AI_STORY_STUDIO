from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.ordering import OrderRequest
from app.schemas.screenplay_entry import (
    ScreenplayEntryCreate,
    ScreenplayEntryResponse,
    ScreenplayEntryUpdate,
)
from app.services.screenplay_service import (
    create_entry,
    delete_entry,
    list_entries,
    reorder_entries,
    update_entry,
)

router = APIRouter(
    prefix="/api/projects/{project_id}/chapters/{chapter_id}/scenes/{scene_id}/screenplay",
    tags=["screenplay"],
)


@router.get("", response_model=list[ScreenplayEntryResponse])
def read_entries(
    project_id: int,
    chapter_id: int,
    scene_id: int,
    db: Session = Depends(get_db),
):
    return list_entries(db, project_id, chapter_id, scene_id)


@router.post("", response_model=ScreenplayEntryResponse, status_code=status.HTTP_201_CREATED)
def add_entry(
    project_id: int,
    chapter_id: int,
    scene_id: int,
    payload: ScreenplayEntryCreate,
    db: Session = Depends(get_db),
):
    return create_entry(db, project_id, chapter_id, scene_id, payload)


@router.put("/{entry_id}", response_model=ScreenplayEntryResponse)
def edit_entry(
    project_id: int,
    chapter_id: int,
    scene_id: int,
    entry_id: int,
    payload: ScreenplayEntryUpdate,
    db: Session = Depends(get_db),
):
    return update_entry(db, project_id, chapter_id, scene_id, entry_id, payload)


@router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_entry(
    project_id: int,
    chapter_id: int,
    scene_id: int,
    entry_id: int,
    db: Session = Depends(get_db),
):
    delete_entry(db, project_id, chapter_id, scene_id, entry_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch("/order", response_model=list[ScreenplayEntryResponse])
def change_entry_order(
    project_id: int,
    chapter_id: int,
    scene_id: int,
    payload: OrderRequest,
    db: Session = Depends(get_db),
):
    return reorder_entries(db, project_id, chapter_id, scene_id, payload.ordered_ids)
