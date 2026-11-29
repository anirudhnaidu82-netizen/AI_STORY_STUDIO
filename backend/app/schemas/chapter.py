from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ChapterCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(default="", max_length=100000)

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        title = value.strip()
        if not title:
            raise ValueError("Chapter title cannot be blank.")
        return title


class ChapterUpdate(ChapterCreate):
    pass


class ChapterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    title: str
    content: str
    position: int
    created_at: datetime
    updated_at: datetime
