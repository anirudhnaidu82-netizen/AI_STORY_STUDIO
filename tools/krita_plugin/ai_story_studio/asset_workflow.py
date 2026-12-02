"""Project-path, manifest, and PNG checks shared by the Krita bridge."""

from __future__ import annotations

import hashlib
import json
import os
import re
import struct
import tempfile
import zlib
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


CHARACTER_RELATIVE_PATH = Path("episodes/ep01/characters/richard_hayes")
REFERENCE_RELATIVE_PATH = (
    CHARACTER_RELATIVE_PATH / "reference" / "richard_hayes_reference_sheet_hires.png"
)
MANIFEST_RELATIVE_PATH = CHARACTER_RELATIVE_PATH / "puppet" / "asset_manifest.json"
WORKING_ASSETS_RELATIVE_PATH = CHARACTER_RELATIVE_PATH / "puppet" / "source_layers"
EXPORTS_RELATIVE_PATH = CHARACTER_RELATIVE_PATH / "puppet" / "exports"
CANDIDATES_RELATIVE_PATH = CHARACTER_RELATIVE_PATH / "puppet" / "candidates"
RECONSTRUCTION_RELATIVE_PATH = CHARACTER_RELATIVE_PATH / "puppet" / "reconstruction"
REGISTERED_LAYER_SIZE = (290, 840)
REGISTERED_LAYER_OFFSET = (255, 450)
TRACING_CANVAS_SIZE = (800, 1800)
MANIFEST_SCHEMA_VERSION = 1
ASSET_STATUSES = {"planned", "working", "imported", "approved", "exported", "validated", "rejected"}
APPROVAL_STATUSES = {"pending", "approved", "rejected"}
VALIDATION_STATUSES = {"not_run", "passed", "failed"}
ASSET_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_PNG_PIXELS = 50_000_000


class WorkflowError(ValueError):
    """A project asset or manifest failed a user-actionable workflow check."""


@dataclass(frozen=True)
class ProjectPaths:
    root: Path
    character_root: Path
    puppet_root: Path
    source_layers: Path
    exports: Path
    manifest: Path


@dataclass(frozen=True)
class PngInfo:
    width: int
    height: int
    format: str
    has_alpha: bool
    has_transparent_pixels: bool
    has_visible_pixels: bool
    sha256: str


def utc_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def resolve_project_paths(project_root: str | Path) -> ProjectPaths:
    supplied_root = Path(project_root).expanduser()
    if not supplied_root.is_absolute():
        raise WorkflowError("Choose an absolute AI STORY STUDIO project folder.")
    try:
        root = supplied_root.resolve(strict=True)
    except OSError as exc:
        raise WorkflowError(f"Project folder is not accessible: {supplied_root}") from exc
    if not root.is_dir():
        raise WorkflowError(f"Project path is not a folder: {root}")

    episode_file = root / "episodes" / "ep01" / "episode.json"
    if not episode_file.is_file():
        raise WorkflowError("The selected folder does not contain episodes/ep01/episode.json.")

    character_root = root / CHARACTER_RELATIVE_PATH
    puppet_root = character_root / "puppet"
    source_layers = root / WORKING_ASSETS_RELATIVE_PATH
    exports = root / EXPORTS_RELATIVE_PATH
    manifest = root / MANIFEST_RELATIVE_PATH
    for path in (character_root, puppet_root, source_layers):
        resolved = path.resolve(strict=False)
        if not resolved.is_relative_to(root):
            raise WorkflowError(f"Project path resolves outside the selected root: {path}")
    if not source_layers.is_dir():
        raise WorkflowError(f"Working-assets folder is missing: {source_layers}")
    return ProjectPaths(root, character_root, puppet_root, source_layers, exports, manifest)


def resolve_working_asset(paths: ProjectPaths, filename: str) -> Path:
    if (
        not filename
        or Path(filename).name != filename
        or Path(filename).suffix.lower() != ".png"
        or filename in {".", ".."}
        or "\x00" in filename
    ):
        raise WorkflowError("Choose a PNG directly inside puppet/source_layers.")

    candidate = paths.source_layers / filename
    try:
        resolved = candidate.resolve(strict=True)
    except OSError as exc:
        raise WorkflowError(f"Working asset is not accessible: {filename}") from exc
    allowed_root = paths.source_layers.resolve(strict=True)
    if candidate.is_symlink() or not resolved.is_relative_to(allowed_root) or not resolved.is_file():
        raise WorkflowError("Working asset must be a regular file inside puppet/source_layers.")
    return resolved


def resolve_export_target(paths: ProjectPaths, asset_id: str) -> Path:
    if not ASSET_ID_PATTERN.fullmatch(asset_id):
        raise WorkflowError(f"Unsafe asset identifier: {asset_id!r}")
    try:
        if paths.exports.is_symlink():
            raise WorkflowError("Export folder cannot be a symbolic link.")
        paths.exports.mkdir(parents=True, exist_ok=True)
        export_root = paths.exports.resolve(strict=True)
    except OSError as exc:
        raise WorkflowError(f"Export folder is not accessible: {paths.exports}") from exc
    if not export_root.is_relative_to(paths.root):
        raise WorkflowError("Export folder resolves outside the configured project.")
    target = export_root / f"{asset_id}.png"
    if target.is_symlink():
        raise WorkflowError("Refusing to export through a symbolic link.")
    if target.exists() and not target.is_file():
        raise WorkflowError(f"Export destination is not a file: {target.name}")
    return target


def _candidate_root(paths: ProjectPaths) -> Path:
    candidate_root = paths.puppet_root / "candidates"
    try:
        if candidate_root.is_symlink():
            raise WorkflowError("Candidate folder cannot be a symbolic link.")
        candidate_root.mkdir(parents=True, exist_ok=True)
        resolved = candidate_root.resolve(strict=True)
        puppet_root = paths.puppet_root.resolve(strict=True)
    except OSError as exc:
        raise WorkflowError(f"Candidate folder is not accessible: {candidate_root}") from exc
    if not resolved.is_relative_to(puppet_root) or not resolved.is_relative_to(paths.root):
        raise WorkflowError("Candidate folder resolves outside the configured project.")
    return resolved


def resolve_candidate_target(paths: ProjectPaths, asset_id: str) -> Path:
    if not ASSET_ID_PATTERN.fullmatch(asset_id):
        raise WorkflowError(f"Unsafe candidate asset identifier: {asset_id!r}")
    target = _candidate_root(paths) / f"{asset_id}.candidate.png"
    if target.is_symlink():
        raise WorkflowError("Refusing to write a candidate through a symbolic link.")
    if target.exists() and not target.is_file():
        raise WorkflowError(f"Candidate destination is not a file: {target.name}")
    return target


def resolve_candidate_report_target(paths: ProjectPaths) -> Path:
    target = _candidate_root(paths) / "traced_candidate_export_report.md"
    if target.is_symlink():
        raise WorkflowError("Refusing to write the candidate report through a symbolic link.")
    if target.exists() and not target.is_file():
        raise WorkflowError(f"Candidate report destination is not a file: {target.name}")
    return target


def resolve_reconstruction_asset(
    paths: ProjectPaths,
    asset_id: str,
    source_file: str | None = None,
) -> Path:
    if not ASSET_ID_PATTERN.fullmatch(asset_id):
        raise WorkflowError(f"Unsafe reconstruction asset identifier: {asset_id!r}")
    if source_file is None:
        relative = Path("reconstruction") / f"{asset_id}.png"
    else:
        relative = Path(source_file)
        if (
            relative.is_absolute()
            or ".." in relative.parts
            or "\x00" in source_file
            or relative.suffix.lower() != ".png"
        ):
            raise WorkflowError("Reconstruction asset path must be a safe project-relative PNG path.")
    reconstruction_root = paths.puppet_root / "reconstruction"
    try:
        if reconstruction_root.is_symlink():
            raise WorkflowError("Reconstruction folder cannot be a symbolic link.")
        resolved_root = reconstruction_root.resolve(strict=True)
        allowed_root = paths.puppet_root.resolve(strict=True)
        candidate = paths.root / relative
        resolved = candidate.resolve(strict=True)
    except OSError as exc:
        raise WorkflowError(f"Reconstruction asset is not accessible: {asset_id}.png") from exc
    if (
        not resolved_root.is_relative_to(allowed_root)
        or not resolved.is_relative_to(resolved_root)
        or resolved.name != f"{asset_id}.png"
        or candidate.is_symlink()
        or not resolved.is_file()
    ):
        raise WorkflowError("Reconstruction asset must be a regular file inside puppet/reconstruction.")
    return resolved


def _read_png(path: Path) -> tuple[PngInfo, bytes]:
    try:
        payload = path.read_bytes()
    except OSError as exc:
        raise WorkflowError(f"PNG cannot be read: {path}") from exc
    if len(payload) < 33 or not payload.startswith(PNG_SIGNATURE):
        raise WorkflowError("File is not a complete PNG.")

    offset = len(PNG_SIGNATURE)
    chunks: list[bytes] = []
    image_header: tuple[int, int, int, int, int] | None = None
    saw_end = False
    saw_idat = False
    while offset + 12 <= len(payload):
        length = struct.unpack_from(">I", payload, offset)[0]
        chunk_type = payload[offset + 4 : offset + 8]
        data_start = offset + 8
        data_end = data_start + length
        crc_end = data_end + 4
        if crc_end > len(payload):
            raise WorkflowError("PNG contains a truncated chunk.")
        data = payload[data_start:data_end]
        expected_crc = struct.unpack_from(">I", payload, data_end)[0]
        if zlib.crc32(chunk_type + data) & 0xFFFFFFFF != expected_crc:
            raise WorkflowError("PNG contains a chunk with an invalid checksum.")
        if offset == len(PNG_SIGNATURE):
            if chunk_type != b"IHDR" or length != 13:
                raise WorkflowError("PNG must begin with a valid IHDR chunk.")
            image_header = struct.unpack(">IIBBBBB", data)
        elif chunk_type == b"IHDR":
            raise WorkflowError("PNG contains more than one IHDR chunk.")
        elif chunk_type == b"IDAT":
            chunks.append(data)
            saw_idat = True
        elif chunk_type == b"IEND":
            if length != 0:
                raise WorkflowError("PNG IEND chunk is invalid.")
            saw_end = True
            offset = crc_end
            break
        offset = crc_end

    if image_header is None or not saw_end or not saw_idat or offset != len(payload):
        raise WorkflowError("PNG is missing its image header or end marker.")
    width, height, bit_depth, color_type, compression, filtering, interlace = image_header
    if width < 1 or height < 1 or width * height > MAX_PNG_PIXELS:
        raise WorkflowError("PNG dimensions are invalid or exceed the 50-megapixel safety limit.")
    if bit_depth != 8 or color_type != 6 or compression != 0 or filtering != 0 or interlace != 0:
        raise WorkflowError("Artwork must be a non-interlaced 8-bit RGBA PNG.")

    row_bytes = width * 4
    expected_size = height * (row_bytes + 1)
    try:
        decompressor = zlib.decompressobj()
        decoded = decompressor.decompress(b"".join(chunks), expected_size + 1)
        if decompressor.unconsumed_tail or len(decoded) > expected_size:
            raise WorkflowError("PNG image data expands beyond its declared dimensions.")
        decoded += decompressor.flush()
    except zlib.error as exc:
        raise WorkflowError("PNG image data cannot be decompressed.") from exc
    if len(decoded) != expected_size or not decompressor.eof or decompressor.unused_data:
        raise WorkflowError("PNG image data does not match its declared dimensions.")

    transparent = False
    visible = False
    previous = bytearray(row_bytes)
    cursor = 0
    for _ in range(height):
        filter_type = decoded[cursor]
        cursor += 1
        row = decoded[cursor : cursor + row_bytes]
        cursor += row_bytes
        if filter_type > 4:
            raise WorkflowError("PNG uses an unsupported scanline filter.")
        if filter_type == 0:
            scanline = row
        else:
            scanline = bytearray(row)
            for index in range(row_bytes):
                left = scanline[index - 4] if index >= 4 else 0
                above = previous[index]
                upper_left = previous[index - 4] if index >= 4 else 0
                if filter_type == 1:
                    scanline[index] = (scanline[index] + left) & 0xFF
                elif filter_type == 2:
                    scanline[index] = (scanline[index] + above) & 0xFF
                elif filter_type == 3:
                    scanline[index] = (scanline[index] + ((left + above) // 2)) & 0xFF
                elif filter_type == 4:
                    base = left + above - upper_left
                    distances = (abs(base - left), abs(base - above), abs(base - upper_left))
                    predictor = (left, above, upper_left)[distances.index(min(distances))]
                    scanline[index] = (scanline[index] + predictor) & 0xFF
        if not (transparent and visible):
            alpha_values = scanline[3::4]
            transparent |= 0 in alpha_values
            visible |= any(alpha_values)
        previous = bytearray(scanline)

    info = PngInfo(
        width=width,
        height=height,
        format="PNG",
        has_alpha=True,
        has_transparent_pixels=transparent,
        has_visible_pixels=visible,
        sha256=hashlib.sha256(payload).hexdigest(),
    )
    return info, payload


def validate_png(path: str | Path, require_transparency: bool = True) -> PngInfo:
    info, _ = _read_png(Path(path))
    if require_transparency and not info.has_transparent_pixels:
        raise WorkflowError("PNG has an alpha channel but no fully transparent pixels.")
    if not info.has_visible_pixels:
        raise WorkflowError("PNG contains no visible artwork.")
    return info


def import_offset(
    image_width: int,
    image_height: int,
    document_width: int,
    document_height: int,
    canvas_offset: tuple[int, int] | list[int] | None = None,
) -> tuple[int, int]:
    if (image_width, image_height) == (document_width, document_height):
        return 0, 0
    expected_width, expected_height = REGISTERED_LAYER_SIZE
    offset_x, offset_y = REGISTERED_LAYER_OFFSET
    if (
        (image_width, image_height) == REGISTERED_LAYER_SIZE
        and (document_width, document_height) == TRACING_CANVAS_SIZE
    ):
        return offset_x, offset_y
    if canvas_offset is not None and len(canvas_offset) == 2:
        custom_x, custom_y = canvas_offset
        if (
            isinstance(custom_x, int)
            and isinstance(custom_y, int)
            and custom_x >= 0
            and custom_y >= 0
            and custom_x + image_width <= document_width
            and custom_y + image_height <= document_height
        ):
            return custom_x, custom_y
    raise WorkflowError(
        "PNG dimensions do not match the document canvas or the registered "
        f"{expected_width} × {expected_height} Richard front-view canvas; artwork was not scaled."
    )


def _validate_manifest(document: Any) -> dict[str, Any]:
    if not isinstance(document, dict) or document.get("schema_version") != MANIFEST_SCHEMA_VERSION:
        raise WorkflowError("Asset manifest has an unsupported schema version.")
    if document.get("character_id") != "richard_hayes":
        raise WorkflowError("Asset manifest is not for Richard Hayes.")
    assets = document.get("assets")
    if not isinstance(assets, list):
        raise WorkflowError("Asset manifest must contain an assets list.")
    seen: set[str] = set()
    for asset in assets:
        if not isinstance(asset, dict):
            raise WorkflowError("Asset manifest contains a malformed asset entry.")
        asset_id = asset.get("id")
        if not isinstance(asset_id, str) or not ASSET_ID_PATTERN.fullmatch(asset_id):
            raise WorkflowError("Asset manifest contains an invalid asset identifier.")
        if asset_id in seen:
            raise WorkflowError(f"Asset manifest contains duplicate identifier: {asset_id}")
        seen.add(asset_id)
        if asset.get("status") not in ASSET_STATUSES:
            raise WorkflowError(f"Asset {asset_id} has an invalid workflow status.")
        if asset.get("approval_status") not in APPROVAL_STATUSES:
            raise WorkflowError(f"Asset {asset_id} has an invalid approval status.")
        if asset.get("validation_status") not in VALIDATION_STATUSES:
            raise WorkflowError(f"Asset {asset_id} has an invalid validation status.")
        for path_field in ("source_file", "source_document", "exported_file"):
            value = asset.get(path_field)
            if value is not None and (
                not isinstance(value, str)
                or Path(value).is_absolute()
                or ".." in Path(value).parts
                or "\x00" in value
            ):
                raise WorkflowError(f"Asset {asset_id} has an unsafe {path_field} path.")
    return document


def load_manifest(paths: ProjectPaths) -> dict[str, Any]:
    if paths.manifest.is_symlink():
        raise WorkflowError("Refusing to read an asset manifest through a symbolic link.")
    try:
        document = json.loads(paths.manifest.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise WorkflowError(f"Asset manifest is missing: {paths.manifest}") from exc
    except (OSError, json.JSONDecodeError) as exc:
        raise WorkflowError(f"Asset manifest cannot be read: {exc}") from exc
    return _validate_manifest(document)


def save_manifest(paths: ProjectPaths, document: dict[str, Any]) -> None:
    _validate_manifest(document)
    if paths.manifest.is_symlink():
        raise WorkflowError("Refusing to replace an asset manifest through a symbolic link.")
    content = (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    temp_path: Path | None = None
    try:
        descriptor, temp_name = tempfile.mkstemp(
            prefix=".asset_manifest.", suffix=".tmp", dir=str(paths.manifest.parent)
        )
        temp_path = Path(temp_name)
        with os.fdopen(descriptor, "wb") as target:
            target.write(content)
            target.flush()
            os.fsync(target.fileno())
        os.replace(temp_path, paths.manifest)
    except OSError as exc:
        raise WorkflowError(f"Asset manifest could not be saved: {exc}") from exc
    finally:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink()


def atomic_commit_file(temp_file: str | Path, destination: str | Path, overwrite: bool = False) -> Path:
    source = Path(temp_file)
    target = Path(destination)
    if source.resolve(strict=True).parent != target.parent.resolve(strict=True):
        raise WorkflowError("Temporary and final export files must share the same directory.")
    if target.is_symlink():
        raise WorkflowError("Refusing to replace an export destination through a symbolic link.")
    if target.exists() and not overwrite:
        raise FileExistsError(f"Export already exists; explicit confirmation is required: {target.name}")
    try:
        if overwrite:
            os.replace(source, target)
        else:
            os.link(source, target)
            source.unlink()
    except OSError as exc:
        raise WorkflowError(f"Could not safely finalize the PNG export: {exc}") from exc
    return target


def find_asset(document: dict[str, Any], asset_id: str) -> dict[str, Any]:
    for asset in document["assets"]:
        if asset["id"] == asset_id:
            return asset
    raise WorkflowError(f"Asset is not listed in the manifest: {asset_id}")


def mark_imported(
    document: dict[str, Any],
    asset_id: str,
    source_file: str,
    source_document: str | None,
    png: PngInfo,
) -> dict[str, Any]:
    asset = find_asset(document, asset_id)
    if asset["approval_status"] == "approved" or asset["status"] in {"approved", "exported", "validated"}:
        raise WorkflowError(f"{asset_id} is already approved or exported; refusing to replace its working state.")
    timestamp = utc_timestamp()
    asset.update(
        status="imported",
        source_file=source_file,
        source_document=source_document,
        width=png.width,
        height=png.height,
        image_format=png.format,
        transparency=png.has_alpha and png.has_transparent_pixels,
        approval_status="pending",
        validation_status="passed",
        validation_scope="png_integrity_and_alpha_only",
        validated_at=timestamp,
        updated_at=timestamp,
        approved_at=None,
        exported_at=None,
    )
    return asset


def approve_asset(document: dict[str, Any], asset_id: str) -> dict[str, Any]:
    asset = find_asset(document, asset_id)
    if asset["status"] != "imported" or asset["approval_status"] != "pending":
        raise WorkflowError(f"{asset_id} must be imported and not yet approved.")
    timestamp = utc_timestamp()
    asset.update(
        status="approved",
        approval_status="approved",
        approved_at=timestamp,
        updated_at=timestamp,
    )
    return asset


def mark_exported(
    document: dict[str, Any],
    asset_id: str,
    exported_file: str,
    png: PngInfo,
) -> dict[str, Any]:
    asset = find_asset(document, asset_id)
    if asset.get("asset_role", "production_component") != "production_component":
        raise WorkflowError(f"{asset_id} is reference-only and cannot be exported as a production asset.")
    if asset["approval_status"] != "approved":
        raise WorkflowError(f"{asset_id} must be explicitly approved before export.")
    timestamp = utc_timestamp()
    asset.update(
        status="exported",
        exported_file=exported_file,
        width=png.width,
        height=png.height,
        image_format=png.format,
        transparency=png.has_alpha and png.has_transparent_pixels,
        approval_status="approved",
        validation_status="not_run",
        exported_at=timestamp,
        validated_at=None,
        updated_at=timestamp,
    )
    return asset


def mark_validated(document: dict[str, Any], asset_id: str, png: PngInfo) -> dict[str, Any]:
    asset = find_asset(document, asset_id)
    if asset["status"] != "exported" or asset["approval_status"] != "approved":
        raise WorkflowError(f"{asset_id} must have an approved exported file before validation.")
    if (asset["width"], asset["height"]) != (png.width, png.height):
        raise WorkflowError(f"Validated dimensions do not match the recorded export for {asset_id}.")
    if not png.has_alpha or not png.has_transparent_pixels or not png.has_visible_pixels:
        raise WorkflowError(f"Exported PNG failed transparency/content validation: {asset_id}")
    timestamp = utc_timestamp()
    asset.update(
        status="validated",
        image_format=png.format,
        transparency=True,
        validation_status="passed",
        validated_at=timestamp,
        updated_at=timestamp,
    )
    return asset
