from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.chapter import Chapter
from app.models.outline_beat import OutlineBeat
from app.models.project import Project
from app.schemas.outline_beat import OutlineBeatCreate, OutlineBeatUpdate


def require_chapter(db: Session, project_id: int, chapter_id: int) -> Chapter:
    chapter = (
        db.query(Chapter)
        .join(Project, Project.id == Chapter.project_id)
        .filter(Chapter.id == chapter_id, Chapter.project_id == project_id)
        .first()
    )
    if chapter is None:
        raise HTTPException(status_code=404, detail="Chapter not found in this project.")
    return chapter


def list_beats(db: Session, project_id: int, chapter_id: int) -> list[OutlineBeat]:
    require_chapter(db, project_id, chapter_id)
    return (
        db.query(OutlineBeat)
        .filter(OutlineBeat.chapter_id == chapter_id)
        .order_by(OutlineBeat.position, OutlineBeat.id)
        .all()
    )


def create_beat(
    db: Session, project_id: int, chapter_id: int, payload: OutlineBeatCreate
) -> OutlineBeat:
    require_chapter(db, project_id, chapter_id)
    last_position = (
        db.query(func.max(OutlineBeat.position))
        .filter(OutlineBeat.chapter_id == chapter_id)
        .scalar()
    ) or 0
    beat = OutlineBeat(
        chapter_id=chapter_id,
        position=last_position + 1,
        **payload.model_dump(),
    )
    db.add(beat)
    db.commit()
    db.refresh(beat)
    return beat


def update_beat(
    db: Session,
    project_id: int,
    chapter_id: int,
    beat_id: int,
    payload: OutlineBeatUpdate,
) -> OutlineBeat:
    require_chapter(db, project_id, chapter_id)
    beat = (
        db.query(OutlineBeat)
        .filter(OutlineBeat.id == beat_id, OutlineBeat.chapter_id == chapter_id)
        .first()
    )
    if beat is None:
        raise HTTPException(status_code=404, detail="Outline beat not found in this chapter.")
    for field, value in payload.model_dump().items():
        setattr(beat, field, value)
    db.commit()
    db.refresh(beat)
    return beat


def delete_beat(db: Session, project_id: int, chapter_id: int, beat_id: int) -> None:
    require_chapter(db, project_id, chapter_id)
    beat = (
        db.query(OutlineBeat)
        .filter(OutlineBeat.id == beat_id, OutlineBeat.chapter_id == chapter_id)
        .first()
    )
    if beat is None:
        raise HTTPException(status_code=404, detail="Outline beat not found in this chapter.")
    db.delete(beat)
    db.commit()


def reorder_beats(
    db: Session, project_id: int, chapter_id: int, ordered_ids: list[int]
) -> list[OutlineBeat]:
    require_chapter(db, project_id, chapter_id)
    beats = (
        db.query(OutlineBeat)
        .filter(OutlineBeat.chapter_id == chapter_id)
        .order_by(OutlineBeat.position, OutlineBeat.id)
        .all()
    )
    _validate_order([beat.id for beat in beats], ordered_ids)
    by_id = {beat.id: beat for beat in beats}
    try:
        for position, beat_id in enumerate(ordered_ids, start=1):
            by_id[beat_id].position = position
        db.commit()
    except Exception:
        db.rollback()
        raise
    return [by_id[beat_id] for beat_id in ordered_ids]


def _validate_order(existing_ids: list[int], ordered_ids: list[int]) -> None:
    if len(ordered_ids) != len(set(ordered_ids)):
        raise HTTPException(status_code=422, detail="Order contains duplicate IDs.")
    if len(existing_ids) != len(ordered_ids) or set(existing_ids) != set(ordered_ids):
        raise HTTPException(
            status_code=422,
            detail="Order must contain every item in this chapter exactly once.",
        )
