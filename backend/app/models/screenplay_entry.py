from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DDL, DateTime, ForeignKey, Integer, String, Text, event
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ScreenplayEntry(Base):
    __tablename__ = "screenplay_entries"
    __table_args__ = (
        CheckConstraint(
            "entry_type IN ('scene_description', 'action', 'dialogue', 'narration', 'transition')",
            name="ck_screenplay_entries_entry_type",
        ),
        CheckConstraint(
            "language_code IN ('te', 'en', 'hi', 'te-en', 'hi-en', 'te-hi', 'te-hi-en')",
            name="ck_screenplay_entries_language_code",
        ),
        CheckConstraint(
            "entry_type = 'dialogue' OR character_id IS NULL",
            name="ck_screenplay_entries_character_only_for_dialogue",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    scene_id: Mapped[int] = mapped_column(
        ForeignKey("scenes.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    entry_type: Mapped[str] = mapped_column(String(32), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    character_id: Mapped[int | None] = mapped_column(
        ForeignKey("characters.id", ondelete="SET NULL"), nullable=True, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    language_code: Mapped[str] = mapped_column(String(10), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    scene: Mapped["Scene"] = relationship()
    character: Mapped["Character | None"] = relationship()


event.listen(
    ScreenplayEntry.__table__,
    "after_create",
    DDL(
        """
        CREATE TRIGGER IF NOT EXISTS screenplay_character_same_project_insert
        BEFORE INSERT ON screenplay_entries
        WHEN NEW.character_id IS NOT NULL
          AND (SELECT project_id FROM characters WHERE id = NEW.character_id)
              IS NOT (
                SELECT chapters.project_id
                FROM scenes JOIN chapters ON chapters.id = scenes.chapter_id
                WHERE scenes.id = NEW.scene_id
              )
        BEGIN
          SELECT RAISE(ABORT, 'screenplay character must belong to the scene project');
        END
        """
    ).execute_if(dialect="sqlite"),
)
event.listen(
    ScreenplayEntry.__table__,
    "after_create",
    DDL(
        """
        CREATE TRIGGER IF NOT EXISTS screenplay_character_same_project_update
        BEFORE UPDATE OF scene_id, character_id ON screenplay_entries
        WHEN NEW.character_id IS NOT NULL
          AND (SELECT project_id FROM characters WHERE id = NEW.character_id)
              IS NOT (
                SELECT chapters.project_id
                FROM scenes JOIN chapters ON chapters.id = scenes.chapter_id
                WHERE scenes.id = NEW.scene_id
              )
        BEGIN
          SELECT RAISE(ABORT, 'screenplay character must belong to the scene project');
        END
        """
    ).execute_if(dialect="sqlite"),
)
