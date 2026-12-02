from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.character import CharacterCreate, CharacterResponse, CharacterUpdate
from app.services.character_service import (
    create_character,
    delete_character,
    list_characters,
    update_character,
)

router = APIRouter(prefix="/api/projects/{project_id}/characters", tags=["characters"])


@router.get("", response_model=list[CharacterResponse])
def read_characters(project_id: int, db: Session = Depends(get_db)):
    return list_characters(db, project_id)


@router.post("", response_model=CharacterResponse, status_code=status.HTTP_201_CREATED)
def add_character(
    project_id: int, payload: CharacterCreate, db: Session = Depends(get_db)
):
    return create_character(db, project_id, payload)


@router.put("/{character_id}", response_model=CharacterResponse)
def edit_character(
    project_id: int,
    character_id: int,
    payload: CharacterUpdate,
    db: Session = Depends(get_db),
):
    return update_character(db, project_id, character_id, payload)


@router.delete("/{character_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_character(
    project_id: int, character_id: int, db: Session = Depends(get_db)
):
    delete_character(db, project_id, character_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
