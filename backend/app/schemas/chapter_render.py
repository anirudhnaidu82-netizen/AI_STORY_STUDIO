from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class CharacterAnimationKeyframe(BaseModel):
    model_config = ConfigDict(extra="forbid")

    time_seconds: float = Field(ge=0, le=1800)
    x: float = Field(ge=-4096, le=4096, description="Character center X in 1280x720 output pixels.")
    y: float = Field(ge=-4096, le=4096, description="Character center Y in 1280x720 output pixels.")
    scale: float = Field(gt=0, le=3)
    rotation_degrees: float = Field(ge=-360, le=360)
    opacity: float = Field(ge=0, le=1)


class SpriteSheetConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    frame_width: int = Field(gt=0, le=4096)
    frame_height: int = Field(gt=0, le=4096)
    columns: int = Field(gt=0, le=256)
    rows: int = Field(gt=0, le=256)
    state_row: int = Field(default=0, ge=0, le=255)

    @model_validator(mode="after")
    def selected_row_exists(self):
        if self.state_row >= self.rows:
            raise ValueError("The selected animation state row must exist in the sprite sheet.")
        return self


FacialExpression = Literal["neutral", "happy", "sad", "angry", "surprised"]
MouthState = Literal["closed", "slightly_open", "open", "wide_open"]


class ExpressionKeyframe(BaseModel):
    model_config = ConfigDict(extra="forbid")

    time_seconds: float = Field(ge=0, le=1800)
    expression: FacialExpression


class DialogueTiming(BaseModel):
    model_config = ConfigDict(extra="forbid")

    screenplay_entry_id: int = Field(gt=0)
    start_time_seconds: float = Field(ge=0, le=1800)
    duration_seconds: float = Field(gt=0, le=1800)


class FacialAnimation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expression_overlays: dict[FacialExpression, str] = Field(default_factory=dict, max_length=5)
    expression_keyframes: list[ExpressionKeyframe] = Field(default_factory=list, max_length=64)
    mouth_overlays: dict[MouthState, str] = Field(default_factory=dict, max_length=4)
    dialogue_timings: list[DialogueTiming] = Field(default_factory=list, max_length=64)
    mouth_sequence: list[MouthState] = Field(
        default_factory=lambda: ["slightly_open", "open", "slightly_open", "closed"],
        min_length=1,
        max_length=16,
    )
    mouth_state_duration_seconds: float = Field(default=0.16, gt=0, le=2)

    @model_validator(mode="after")
    def validate_timeline(self):
        times = [cue.time_seconds for cue in self.expression_keyframes]
        if any(current <= previous for previous, current in zip(times, times[1:])):
            raise ValueError("Expression keyframe times must be strictly increasing.")
        entry_ids = [timing.screenplay_entry_id for timing in self.dialogue_timings]
        if len(entry_ids) != len(set(entry_ids)):
            raise ValueError("Each screenplay entry may only have one dialogue timing.")
        return self


class CharacterAnimation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sprite_filename: str = Field(min_length=1, max_length=255)
    keyframes: list[CharacterAnimationKeyframe] = Field(min_length=2, max_length=32)
    sprite_sheet: SpriteSheetConfig | None = None
    animation_state: Literal["idle", "walk", "run"] = "walk"
    animation_fps: float = Field(default=8, gt=0, le=60)
    playback_speed: float = Field(default=1, gt=0, le=4)
    loop: bool = True
    facing: Literal["left", "right"] = "right"
    facial_animation: FacialAnimation | None = None

    @model_validator(mode="after")
    def keyframes_are_ordered(self):
        times = [frame.time_seconds for frame in self.keyframes]
        if times[0] != 0:
            raise ValueError("The first character keyframe must start at 0 seconds.")
        if any(current <= previous for previous, current in zip(times, times[1:])):
            raise ValueError("Character keyframe times must be strictly increasing.")
        return self


class SceneImageAssignment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scene_id: int = Field(gt=0)
    image_filename: str = Field(min_length=1, max_length=255)
    duration_seconds: float | None = Field(default=None, gt=0)
    character_animation: CharacterAnimation | None = None


class ChapterRenderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenes: list[SceneImageAssignment] = Field(min_length=1)


class ChapterRenderResponse(BaseModel):
    project_id: int
    chapter_id: int
    filename: str
    relative_path: str
    scene_count: int
