from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CharacterCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    role: str | None = Field(default=None, max_length=100)
    visual_description: str = Field(default="", max_length=10000)
    personality: str = Field(default="", max_length=10000)
    notes: str = Field(default="", max_length=10000)

    @field_validator("name")
    @classmethod
    def name_must_not_be_blank(cls, value: str) -> str:
        name = value.strip()
        if not name:
            raise ValueError("Character name cannot be blank.")
        return name


class CharacterUpdate(CharacterCreate):
    pass


class CharacterResponse(CharacterCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    created_at: datetime
    updated_at: datetime
