"""Portable, provider-neutral episode production instructions."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ProductionModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EpisodeMetadata(ProductionModel):
    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    series: str = Field(min_length=1)
    episode_number: int = Field(gt=0)
    target_duration_seconds: int = Field(ge=60, le=90)
    language: str = "en"
    status: Literal["development", "assets_needed", "ready", "rendered"] = "development"
    logline: str = ""
    script_source: str = ""


class EpisodeCharacter(ProductionModel):
    id: str = Field(pattern=r"^[a-z0-9_]+$")
    name: str
    age: int = Field(gt=0)
    asset_ids: list[str] = Field(default_factory=list)


class Location(ProductionModel):
    id: str = Field(pattern=r"^[a-z0-9_]+$")
    name: str
    asset_ids: list[str] = Field(default_factory=list)


class Asset(ProductionModel):
    id: str
    category: Literal["character", "background", "prop", "audio", "artwork", "render"]
    filename: str
    path: str
    format: str
    width: int | None = None
    height: int | None = None
    has_transparency: bool | None = None
    readiness: Literal["missing", "reference", "static", "animation_ready", "unknown", "rendered"]
    notes: str = ""
    character_id: str | None = None
    location_id: str | None = None


class Dialogue(ProductionModel):
    speaker_id: str | None = None
    text: str
    start_seconds: float = Field(ge=0)
    end_seconds: float = Field(gt=0)
    delivery: str = ""

    @model_validator(mode="after")
    def valid_range(self):
        if self.end_seconds <= self.start_seconds:
            raise ValueError("Dialogue end_seconds must be after start_seconds")
        return self


class TimedCue(ProductionModel):
    start_seconds: float = Field(ge=0)
    end_seconds: float = Field(gt=0)
    asset_id: str | None = None
    description: str = ""

    @model_validator(mode="after")
    def valid_range(self):
        if self.end_seconds <= self.start_seconds:
            raise ValueError("Cue end_seconds must be after start_seconds")
        return self


class Scene(ProductionModel):
    id: str = Field(pattern=r"^[a-z0-9_]+$")
    order: int = Field(gt=0)
    title: str
    description: str = ""
    action: list[str] = Field(default_factory=list)
    duration_seconds: float = Field(gt=0, le=90)
    location_id: str | None = None
    background_asset_id: str | None = None
    character_ids: list[str] = Field(default_factory=list)
    dialogue: list[Dialogue] = Field(default_factory=list)
    voice_direction: str = ""
    character_positions: dict[str, dict[str, float | str]] = Field(default_factory=dict)
    facial_expressions: dict[str, str] = Field(default_factory=dict)
    character_movement: list[dict[str, object]] = Field(default_factory=list)
    camera: dict[str, object] = Field(default_factory=lambda: {"framing": "medium", "movement": "static"})
    prop_ids: list[str] = Field(default_factory=list)
    continuity_notes: list[str] = Field(default_factory=list)
    closing_text: str = ""
    music: list[TimedCue] = Field(default_factory=list)
    sound_effects: list[TimedCue] = Field(default_factory=list)
    transition_in: str = "cut"
    transition_out: str = "cut"
    subtitles: list[Dialogue] = Field(default_factory=list)


class RenderSettings(ProductionModel):
    width: int = Field(gt=0, le=8192)
    height: int = Field(gt=0, le=8192)
    fps: int = Field(gt=0, le=120)
    format: str
    codec: str


class EpisodeProduction(ProductionModel):
    schema_version: str = "1.0.0"
    metadata: EpisodeMetadata
    characters: list[EpisodeCharacter]
    locations: list[Location]
    assets: list[Asset] = Field(default_factory=list)
    scenes: list[Scene] = Field(default_factory=list)
    rendering: RenderSettings

    @model_validator(mode="after")
    def references_and_order(self):
        character_ids = [item.id for item in self.characters]
        if len(character_ids) != len(set(character_ids)):
            raise ValueError("Character IDs must be unique")
        location_ids = [item.id for item in self.locations]
        asset_ids = [item.id for item in self.assets]
        if len(asset_ids) != len(set(asset_ids)):
            raise ValueError("Asset IDs must be unique")
        orders = [scene.order for scene in self.scenes]
        if sorted(orders) != list(range(1, len(orders) + 1)):
            raise ValueError("Scene orders must be unique and contiguous from 1")
        ids = set(character_ids)
        location_set = set(location_ids)
        assets = set(asset_ids)
        for character in self.characters:
            if not set(character.asset_ids) <= assets:
                raise ValueError(f"Unknown asset reference for character {character.id}")
        for location in self.locations:
            if not set(location.asset_ids) <= assets:
                raise ValueError(f"Unknown asset reference for location {location.id}")
        for scene in self.scenes:
            if scene.location_id is not None and scene.location_id not in location_set:
                raise ValueError(f"Unknown location {scene.location_id} in {scene.id}")
            if scene.background_asset_id is not None and scene.background_asset_id not in assets:
                raise ValueError(f"Unknown background asset {scene.background_asset_id} in {scene.id}")
            if not set(scene.character_ids) <= ids:
                raise ValueError(f"Unknown character in scene {scene.id}")
            if any(line.speaker_id and line.speaker_id not in ids for line in scene.dialogue):
                raise ValueError(f"Unknown dialogue speaker in scene {scene.id}")
            if any(line.speaker_id and line.speaker_id not in ids for line in scene.subtitles):
                raise ValueError(f"Unknown subtitle speaker in scene {scene.id}")
            if any(line.end_seconds > scene.duration_seconds for line in [*scene.dialogue, *scene.subtitles]):
                raise ValueError(f"Dialogue or subtitle timing exceeds scene {scene.id}")
            if any(cue.end_seconds > scene.duration_seconds for cue in [*scene.music, *scene.sound_effects]):
                raise ValueError(f"Audio cue timing exceeds scene {scene.id}")
            if not set(scene.prop_ids) <= {asset.id for asset in self.assets if asset.category == "prop"}:
                raise ValueError(f"Unknown prop asset in scene {scene.id}")
        if self.rendering.width * 16 != self.rendering.height * 9:
            raise ValueError("Rendering dimensions must use a 9:16 vertical aspect ratio")
        if self.rendering.format.lower() != "mp4" or self.rendering.codec.lower() not in {"h264", "libx264"}:
            raise ValueError("Rendering format must be MP4 with H.264 video")
        return self
