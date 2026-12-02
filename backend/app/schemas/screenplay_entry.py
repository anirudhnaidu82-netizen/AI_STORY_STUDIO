from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator


ScreenplayEntryType = Literal[
    "scene_description",
    "action",
    "dialogue",
    "narration",
    "transition",
]
ScreenplayLanguageCode = Literal["te", "en", "hi", "te-en", "hi-en", "te-hi", "te-hi-en"]


class ScreenplayEntryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entry_type: ScreenplayEntryType
    content: str
    character_id: int | None = None
    language_code: ScreenplayLanguageCode

    @model_validator(mode="after")
    def character_is_only_for_dialogue(self):
        if self.entry_type != "dialogue" and self.character_id is not None:
            raise ValueError("Only dialogue entries may reference a character.")
        return self


class ScreenplayEntryUpdate(ScreenplayEntryCreate):
    pass


class ScreenplayEntryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    scene_id: int
    entry_type: ScreenplayEntryType
    content: str
    character_id: int | None
    position: int
    language_code: ScreenplayLanguageCode
    created_at: datetime
    updated_at: datetime
