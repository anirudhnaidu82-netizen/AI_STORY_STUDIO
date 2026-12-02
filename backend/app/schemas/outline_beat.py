from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class OutlineBeatCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    summary: str = Field(default="", max_length=20000)
    estimated_duration_seconds: int | None = Field(default=None, ge=0)

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        title = value.strip()
        if not title:
            raise ValueError("Outline beat title cannot be blank.")
        return title


class OutlineBeatUpdate(OutlineBeatCreate):
    pass


class OutlineBeatResponse(OutlineBeatCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    chapter_id: int
    position: int
    created_at: datetime
    updated_at: datetime
