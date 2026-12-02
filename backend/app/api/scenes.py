from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.ordering import OrderRequest
from app.schemas.scene import SceneCreate, SceneResponse, SceneUpdate
from app.services.scene_service import (
    create_scene,
    delete_scene,
    list_scenes,
    reorder_scenes,
    update_scene,
)

router = APIRouter(
    prefix="/api/projects/{project_id}/chapters/{chapter_id}/scenes", tags=["scenes"]
)


@router.get("", response_model=list[SceneResponse])
def read_scenes(project_id: int, chapter_id: int, db: Session = Depends(get_db)):
    return list_scenes(db, project_id, chapter_id)


@router.post("", response_model=SceneResponse, status_code=status.HTTP_201_CREATED)
def add_scene(
    project_id: int,
    chapter_id: int,
    payload: SceneCreate,
    db: Session = Depends(get_db),
):
    return create_scene(db, project_id, chapter_id, payload)


@router.put("/{scene_id}", response_model=SceneResponse)
def edit_scene(
    project_id: int,
    chapter_id: int,
    scene_id: int,
    payload: SceneUpdate,
    db: Session = Depends(get_db),
):
    return update_scene(db, project_id, chapter_id, scene_id, payload)


@router.patch("/order", response_model=list[SceneResponse])
def change_scene_order(
    project_id: int,
    chapter_id: int,
    payload: OrderRequest,
    db: Session = Depends(get_db),
):
    return reorder_scenes(db, project_id, chapter_id, payload.ordered_ids)


@router.delete("/{scene_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_scene(
    project_id: int,
    chapter_id: int,
    scene_id: int,
    db: Session = Depends(get_db),
):
    delete_scene(db, project_id, chapter_id, scene_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
