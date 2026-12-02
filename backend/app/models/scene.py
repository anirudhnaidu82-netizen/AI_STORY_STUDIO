from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    DDL,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
    event,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


scene_characters = Table(
    "scene_characters",
    Base.metadata,
    Column("scene_id", ForeignKey("scenes.id", ondelete="CASCADE"), primary_key=True),
    Column(
        "character_id",
        ForeignKey("characters.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Scene(Base):
    __tablename__ = "scenes"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    chapter_id: Mapped[int] = mapped_column(
        ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    outline_beat_id: Mapped[int | None] = mapped_column(
        ForeignKey("outline_beats.id", ondelete="SET NULL"), nullable=True, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    estimated_duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    chapter: Mapped["Chapter"] = relationship()
    outline_beat: Mapped["OutlineBeat | None"] = relationship()
    characters: Mapped[list["Character"]] = relationship(
        secondary=scene_characters, back_populates="scenes"
    )


# These cross-table ownership rules cannot be expressed by the direct foreign
# keys alone. SQLite triggers enforce them without changing Project or Chapter.
event.listen(
    Scene.__table__,
    "after_create",
    DDL(
        """
        CREATE TRIGGER IF NOT EXISTS scene_outline_beat_same_chapter_insert
        BEFORE INSERT ON scenes
        WHEN NEW.outline_beat_id IS NOT NULL
          AND (SELECT chapter_id FROM outline_beats WHERE id = NEW.outline_beat_id)
              IS NOT NEW.chapter_id
        BEGIN
          SELECT RAISE(ABORT, 'scene outline beat must belong to the same chapter');
        END
        """
    ).execute_if(dialect="sqlite"),
)
event.listen(
    Scene.__table__,
    "after_create",
    DDL(
        """
        CREATE TRIGGER IF NOT EXISTS scene_outline_beat_same_chapter_update
        BEFORE UPDATE OF chapter_id, outline_beat_id ON scenes
        WHEN NEW.outline_beat_id IS NOT NULL
          AND (SELECT chapter_id FROM outline_beats WHERE id = NEW.outline_beat_id)
              IS NOT NEW.chapter_id
        BEGIN
          SELECT RAISE(ABORT, 'scene outline beat must belong to the same chapter');
        END
        """
    ).execute_if(dialect="sqlite"),
)
event.listen(
    scene_characters,
    "after_create",
    DDL(
        """
        CREATE TRIGGER IF NOT EXISTS scene_character_same_project_insert
        BEFORE INSERT ON scene_characters
        WHEN (SELECT chapters.project_id
              FROM scenes JOIN chapters ON chapters.id = scenes.chapter_id
              WHERE scenes.id = NEW.scene_id)
             IS NOT (SELECT project_id FROM characters WHERE id = NEW.character_id)
        BEGIN
          SELECT RAISE(ABORT, 'scene character must belong to the same project');
        END
        """
    ).execute_if(dialect="sqlite"),
)
event.listen(
    scene_characters,
    "after_create",
    DDL(
        """
        CREATE TRIGGER IF NOT EXISTS scene_character_same_project_update
        BEFORE UPDATE OF scene_id, character_id ON scene_characters
        WHEN (SELECT chapters.project_id
              FROM scenes JOIN chapters ON chapters.id = scenes.chapter_id
              WHERE scenes.id = NEW.scene_id)
             IS NOT (SELECT project_id FROM characters WHERE id = NEW.character_id)
        BEGIN
          SELECT RAISE(ABORT, 'scene character must belong to the same project');
        END
        """
    ).execute_if(dialect="sqlite"),
)
