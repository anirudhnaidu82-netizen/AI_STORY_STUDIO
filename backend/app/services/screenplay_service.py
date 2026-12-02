from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.character import Character
from app.models.scene import Scene
from app.models.screenplay_entry import ScreenplayEntry
from app.schemas.screenplay_entry import ScreenplayEntryCreate, ScreenplayEntryUpdate
from app.services.outline_service import _validate_order, require_chapter


def require_scene(db: Session, project_id: int, chapter_id: int, scene_id: int) -> Scene:
    require_chapter(db, project_id, chapter_id)
    scene = (
        db.query(Scene)
        .filter(Scene.id == scene_id, Scene.chapter_id == chapter_id)
        .first()
    )
    if scene is None:
        raise HTTPException(status_code=404, detail="Scene not found in this chapter.")
    return scene


def list_entries(
    db: Session, project_id: int, chapter_id: int, scene_id: int
) -> list[ScreenplayEntry]:
    require_scene(db, project_id, chapter_id, scene_id)
    return (
        db.query(ScreenplayEntry)
        .filter(ScreenplayEntry.scene_id == scene_id)
        .order_by(ScreenplayEntry.position, ScreenplayEntry.id)
        .all()
    )


def _validate_character(
    db: Session, scene: Scene, character_id: int | None
) -> Character | None:
    if character_id is None:
        return None
    character = (
        db.query(Character)
        .filter(
            Character.id == character_id,
            Character.project_id == scene.chapter.project_id,
        )
        .first()
    )
    if character is None:
        raise HTTPException(
            status_code=422,
            detail="Character must belong to the project that owns this scene.",
        )
    return character


def create_entry(
    db: Session,
    project_id: int,
    chapter_id: int,
    scene_id: int,
    payload: ScreenplayEntryCreate,
) -> ScreenplayEntry:
    scene = require_scene(db, project_id, chapter_id, scene_id)
    character = _validate_character(db, scene, payload.character_id)
    last_position = (
        db.query(func.max(ScreenplayEntry.position))
        .filter(ScreenplayEntry.scene_id == scene_id)
        .scalar()
    ) or 0
    entry = ScreenplayEntry(
        scene_id=scene_id,
        entry_type=payload.entry_type,
        content=payload.content,
        character=character,
        position=last_position + 1,
        language_code=payload.language_code,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def update_entry(
    db: Session,
    project_id: int,
    chapter_id: int,
    scene_id: int,
    entry_id: int,
    payload: ScreenplayEntryUpdate,
) -> ScreenplayEntry:
    scene = require_scene(db, project_id, chapter_id, scene_id)
    entry = (
        db.query(ScreenplayEntry)
        .filter(ScreenplayEntry.id == entry_id, ScreenplayEntry.scene_id == scene_id)
        .first()
    )
    if entry is None:
        raise HTTPException(status_code=404, detail="Screenplay entry not found in this scene.")
    character = _validate_character(db, scene, payload.character_id)
    entry.entry_type = payload.entry_type
    entry.content = payload.content
    entry.character = character
    entry.language_code = payload.language_code
    db.commit()
    db.refresh(entry)
    return entry


def delete_entry(
    db: Session, project_id: int, chapter_id: int, scene_id: int, entry_id: int
) -> None:
    require_scene(db, project_id, chapter_id, scene_id)
    entry = (
        db.query(ScreenplayEntry)
        .filter(ScreenplayEntry.id == entry_id, ScreenplayEntry.scene_id == scene_id)
        .first()
    )
    if entry is None:
        raise HTTPException(status_code=404, detail="Screenplay entry not found in this scene.")
    db.delete(entry)
    db.commit()


def reorder_entries(
    db: Session,
    project_id: int,
    chapter_id: int,
    scene_id: int,
    ordered_ids: list[int],
) -> list[ScreenplayEntry]:
    require_scene(db, project_id, chapter_id, scene_id)
    entries = (
        db.query(ScreenplayEntry)
        .filter(ScreenplayEntry.scene_id == scene_id)
        .order_by(ScreenplayEntry.position, ScreenplayEntry.id)
        .all()
    )
    _validate_order([entry.id for entry in entries], ordered_ids)
    by_id = {entry.id: entry for entry in entries}
    try:
        for position, entry_id in enumerate(ordered_ids, start=1):
            by_id[entry_id].position = position
        db.commit()
    except Exception:
        db.rollback()
        raise
    return [by_id[entry_id] for entry_id in ordered_ids]
