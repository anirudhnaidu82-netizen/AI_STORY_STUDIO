import json
import struct
from pathlib import Path

from pydantic import ValidationError

from app.core.config import PROJECT_ROOT
from app.schemas.episode_production import EpisodeProduction

EPISODE_DIR = PROJECT_ROOT / "episodes" / "ep01"
EPISODE_FILE = EPISODE_DIR / "episode.json"


def _image_properties(path: Path) -> dict:
    """Read common raster headers without adding an imaging dependency."""
    with path.open("rb") as source:
        header = source.read(32)
        if header.startswith(b"\x89PNG\r\n\x1a\n") and len(header) >= 26:
            width, height = struct.unpack(">II", header[16:24])
            color_type = header[25]
            transparency = color_type in (4, 6)
            if color_type == 3:
                source.seek(8)
                while True:
                    chunk_header = source.read(8)
                    if len(chunk_header) != 8:
                        break
                    chunk_length = struct.unpack(">I", chunk_header[:4])[0]
                    chunk_type = chunk_header[4:]
                    if chunk_type == b"tRNS":
                        transparency = True
                    if chunk_type == b"IEND":
                        break
                    source.seek(chunk_length + 4, 1)
            return {"format": "PNG", "width": width, "height": height, "has_transparency": transparency}
        if header.startswith(b"\xff\xd8"):
            source.seek(2)
            while True:
                marker = source.read(1)
                if not marker:
                    break
                if marker != b"\xff":
                    continue
                code = source.read(1)
                if code in (b"\xc0", b"\xc1", b"\xc2", b"\xc3", b"\xc5", b"\xc6", b"\xc7", b"\xc9", b"\xca", b"\xcb", b"\xcd", b"\xce", b"\xcf"):
                    length = struct.unpack(">H", source.read(2))[0]
                    bits, height, width = struct.unpack(">BHH", source.read(5))
                    return {"format": "JPEG", "width": width, "height": height, "has_transparency": False}
                if code in (b"\xd8", b"\xd9") or not code:
                    continue
                length_data = source.read(2)
                if len(length_data) != 2:
                    break
                length = struct.unpack(">H", length_data)[0]
                source.seek(length - 2, 1)
    return {"format": path.suffix.lstrip(".").upper(), "width": None, "height": None, "has_transparency": None}


def get_production_workspace() -> dict:
    document = json.loads(EPISODE_FILE.read_text(encoding="utf-8"))
    validation_errors: list[str] = []
    try:
        episode = EpisodeProduction.model_validate(document)
    except ValidationError as error:
        episode = None
        validation_errors.extend(item["msg"] for item in error.errors())

    inventory = []
    for item in document.get("assets", []):
        relative = item.get("path", "")
        path = (PROJECT_ROOT / relative).resolve()
        if not path.is_relative_to(PROJECT_ROOT.resolve()):
            validation_errors.append(f"Asset path escapes repository: {relative}")
            continue
        result = {**item, "exists": path.is_file(), "width": None, "height": None, "format": item.get("format", ""), "has_transparency": None}
        if path.is_file() and path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}:
            result.update(_image_properties(path))
            if result["width"] is None or result["height"] is None:
                validation_errors.append(f"Could not read image dimensions: {relative}")
            for dimension in ("width", "height"):
                if item.get(dimension) is not None and item[dimension] != result[dimension]:
                    validation_errors.append(f"Declared {dimension} does not match image: {relative}")
            if item.get("format") and item["format"].upper() != result["format"].upper():
                validation_errors.append(f"Declared format does not match image: {relative}")
            if item.get("has_transparency") is not None and item["has_transparency"] != result["has_transparency"]:
                validation_errors.append(f"Declared transparency does not match image: {relative}")
        elif not path.is_file() and item.get("readiness") != "missing":
            validation_errors.append(f"Asset file is missing: {relative}")
        inventory.append(result)

    if episode:
        assets_by_id = {asset["id"]: asset for asset in inventory}
        used_locations = {scene.location_id for scene in episode.scenes if scene.location_id}
        for location in episode.locations:
            if location.id in used_locations and not any(
                asset.category == "background" and asset.location_id == location.id
                and assets_by_id.get(asset.id, {}).get("exists")
                for asset in episode.assets
            ):
                validation_errors.append(f"Missing background for location {location.name}")
        for scene in episode.scenes:
            if not scene.background_asset_id or not assets_by_id.get(scene.background_asset_id, {}).get("exists"):
                validation_errors.append(f"Missing background for scene {scene.id}")
            for prop_id in scene.prop_ids:
                if not assets_by_id.get(prop_id, {}).get("exists"):
                    validation_errors.append(f"Missing prop asset {prop_id} for scene {scene.id}")
        duration = sum(scene.duration_seconds for scene in episode.scenes)
        if episode.scenes and not 60 <= duration <= 90:
            validation_errors.append(f"Scene duration total ({duration:g}s) is outside the 60–90s target")
        if not episode.scenes:
            validation_errors.append("No scenes are defined; the established Episode 1 script is not present in project files")
        if not episode.metadata.script_source:
            validation_errors.append("Definitive Episode 1 script source is missing")
        # Readiness is based on real files and image properties, not pose count or filenames.
        for character in episode.characters:
            linked = [a for a in inventory if a.get("id") in character.asset_ids and a.get("exists")]
            if not linked:
                validation_errors.append(f"Missing character asset for {character.name}")

    return {
        "episode": document,
        "assets": inventory,
        "character_readiness": [
            {"id": c["id"], "name": c["name"], "readiness": "ready" if any(a["exists"] and a["id"] in c.get("asset_ids", []) for a in inventory) else "missing"}
            for c in document.get("characters", [])
        ],
        "background_readiness": [
            {"id": location["id"], "name": location["name"], "readiness": "ready" if any(a["exists"] and a.get("location_id") == location["id"] for a in inventory) else "missing"}
            for location in document.get("locations", [])
        ],
        "scene_readiness": [
            {
                "id": scene["id"],
                "order": scene["order"],
                "title": scene["title"],
                "duration_seconds": scene["duration_seconds"],
                "location": next((location["name"] for location in document.get("locations", []) if location["id"] == scene.get("location_id")), "Unknown location"),
                "characters": [character["name"] for character in document.get("characters", []) if character["id"] in scene.get("character_ids", [])],
                "dialogue": [
                    {"speaker": next((character["name"] for character in document.get("characters", []) if character["id"] == line.get("speaker_id")), "Narrator"), "text": line["text"]}
                    for line in scene.get("dialogue", [])
                ],
                "readiness": "ready" if scene.get("background_asset_id") and any(a["exists"] and a["id"] == scene["background_asset_id"] for a in inventory) else "missing",
            }
            for scene in sorted(document.get("scenes", []), key=lambda item: item["order"])
        ],
        "validation": {"valid": not validation_errors, "errors": validation_errors},
    }
