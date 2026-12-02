from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class SceneCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    summary: str = Field(default="", max_length=20000)
    outline_beat_id: int | None = None
    estimated_duration_seconds: int | None = Field(default=None, ge=0)
    character_ids: list[int] = Field(default_factory=list)

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        title = value.strip()
        if not title:
            raise ValueError("Scene title cannot be blank.")
        return title

    @field_validator("character_ids")
    @classmethod
    def character_ids_must_be_unique(cls, value: list[int]) -> list[int]:
        if len(value) != len(set(value)):
            raise ValueError("Character IDs must not contain duplicates.")
        return value


class SceneUpdate(SceneCreate):
    pass


class SceneResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    chapter_id: int
    title: str
    summary: str
    outline_beat_id: int | None
    estimated_duration_seconds: int | None
    position: int
    character_ids: list[int]
    created_at: datetime
    updated_at: datetime

    @model_validator(mode="before")
    @classmethod
    def include_character_ids(cls, obj):
        # SQLAlchemy stores the many-to-many relation as Character objects;
        # expose their stable IDs in the API representation.
        if not isinstance(obj, dict):
            obj = {
                "id": obj.id,
                "chapter_id": obj.chapter_id,
                "title": obj.title,
                "summary": obj.summary,
                "outline_beat_id": obj.outline_beat_id,
                "estimated_duration_seconds": obj.estimated_duration_seconds,
                "position": obj.position,
                "character_ids": [character.id for character in obj.characters],
                "created_at": obj.created_at,
                "updated_at": obj.updated_at,
            }
        return obj
