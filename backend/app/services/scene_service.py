from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.character import Character
from app.models.outline_beat import OutlineBeat
from app.models.scene import Scene
from app.models.screenplay_entry import ScreenplayEntry
from app.schemas.scene import SceneCreate, SceneUpdate
from app.services.outline_service import _validate_order, require_chapter


def list_scenes(db: Session, project_id: int, chapter_id: int) -> list[Scene]:
    require_chapter(db, project_id, chapter_id)
    return (
        db.query(Scene)
        .filter(Scene.chapter_id == chapter_id)
        .order_by(Scene.position, Scene.id)
        .all()
    )


def _validate_relations(
    db: Session, project_id: int, chapter_id: int, beat_id: int | None, character_ids: list[int]
) -> list[Character]:
    if beat_id is not None:
        beat = (
            db.query(OutlineBeat)
            .filter(OutlineBeat.id == beat_id, OutlineBeat.chapter_id == chapter_id)
            .first()
        )
        if beat is None:
            raise HTTPException(
                status_code=422,
                detail="Outline beat must belong to the scene's chapter.",
            )

    if not character_ids:
        return []
    characters = (
        db.query(Character)
        .filter(Character.project_id == project_id, Character.id.in_(character_ids))
        .all()
    )
    if len(characters) != len(character_ids):
        raise HTTPException(
            status_code=422,
            detail="Every assigned character must belong to the scene's project.",
        )
    return characters


def create_scene(
    db: Session, project_id: int, chapter_id: int, payload: SceneCreate
) -> Scene:
    require_chapter(db, project_id, chapter_id)
    values = payload.model_dump()
    character_ids = values.pop("character_ids")
    characters = _validate_relations(
        db, project_id, chapter_id, values["outline_beat_id"], character_ids
    )
    last_position = (
        db.query(func.max(Scene.position)).filter(Scene.chapter_id == chapter_id).scalar()
    ) or 0
    scene = Scene(
        chapter_id=chapter_id,
        position=last_position + 1,
        characters=characters,
        **values,
    )
    db.add(scene)
    db.commit()
    db.refresh(scene)
    return scene


def update_scene(
    db: Session,
    project_id: int,
    chapter_id: int,
    scene_id: int,
    payload: SceneUpdate,
) -> Scene:
    require_chapter(db, project_id, chapter_id)
    scene = (
        db.query(Scene)
        .filter(Scene.id == scene_id, Scene.chapter_id == chapter_id)
        .first()
    )
    if scene is None:
        raise HTTPException(status_code=404, detail="Scene not found in this chapter.")

    values = payload.model_dump()
    character_ids = values.pop("character_ids")
    characters = _validate_relations(
        db, project_id, chapter_id, values["outline_beat_id"], character_ids
    )
    for field, value in values.items():
        setattr(scene, field, value)
    scene.characters = characters
    db.commit()
    db.refresh(scene)
    return scene


def delete_scene(db: Session, project_id: int, chapter_id: int, scene_id: int) -> None:
    require_chapter(db, project_id, chapter_id)
    scene = (
        db.query(Scene)
        .filter(Scene.id == scene_id, Scene.chapter_id == chapter_id)
        .first()
    )
    if scene is None:
        raise HTTPException(status_code=404, detail="Scene not found in this chapter.")
    has_screenplay = (
        db.query(ScreenplayEntry.id)
        .filter(ScreenplayEntry.scene_id == scene_id)
        .first()
        is not None
    )
    if has_screenplay:
        raise HTTPException(
            status_code=409,
            detail="Scene has screenplay entries. Delete its screenplay entries before deleting the scene.",
        )
    try:
        db.delete(scene)
        db.commit()
    except IntegrityError:
        db.rollback()
        has_screenplay = (
            db.query(ScreenplayEntry.id)
            .filter(ScreenplayEntry.scene_id == scene_id)
            .first()
            is not None
        )
        if has_screenplay:
            raise HTTPException(
                status_code=409,
                detail="Scene has screenplay entries. Delete its screenplay entries before deleting the scene.",
            ) from None
        raise


def reorder_scenes(
    db: Session, project_id: int, chapter_id: int, ordered_ids: list[int]
) -> list[Scene]:
    require_chapter(db, project_id, chapter_id)
    scenes = (
        db.query(Scene)
        .filter(Scene.chapter_id == chapter_id)
        .order_by(Scene.position, Scene.id)
        .all()
    )
    _validate_order([scene.id for scene in scenes], ordered_ids)
    by_id = {scene.id: scene for scene in scenes}
    try:
        for position, scene_id in enumerate(ordered_ids, start=1):
            by_id[scene_id].position = position
        db.commit()
    except Exception:
        db.rollback()
        raise
    return [by_id[scene_id] for scene_id in ordered_ids]
