from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.character import Character
from app.models.project import Project
from app.models.scene import scene_characters
from app.schemas.character import CharacterCreate, CharacterUpdate


def require_project(db: Session, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project


def list_characters(db: Session, project_id: int) -> list[Character]:
    require_project(db, project_id)
    return (
        db.query(Character)
        .filter(Character.project_id == project_id)
        .order_by(Character.name, Character.id)
        .all()
    )


def create_character(db: Session, project_id: int, payload: CharacterCreate) -> Character:
    require_project(db, project_id)
    character = Character(project_id=project_id, **payload.model_dump())
    db.add(character)
    db.commit()
    db.refresh(character)
    return character


def update_character(
    db: Session, project_id: int, character_id: int, payload: CharacterUpdate
) -> Character:
    character = (
        db.query(Character)
        .filter(Character.id == character_id, Character.project_id == project_id)
        .first()
    )
    if character is None:
        raise HTTPException(status_code=404, detail="Character not found.")
    for field, value in payload.model_dump().items():
        setattr(character, field, value)
    db.commit()
    db.refresh(character)
    return character


def delete_character(db: Session, project_id: int, character_id: int) -> None:
    character = (
        db.query(Character)
        .filter(Character.id == character_id, Character.project_id == project_id)
        .first()
    )
    if character is None:
        raise HTTPException(status_code=404, detail="Character not found.")

    is_in_use = (
        db.query(scene_characters.c.scene_id)
        .filter(scene_characters.c.character_id == character_id)
        .first()
        is not None
    )
    if is_in_use:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Character is assigned to one or more scenes. Remove those assignments before deleting it.",
        )

    db.delete(character)
    db.commit()
