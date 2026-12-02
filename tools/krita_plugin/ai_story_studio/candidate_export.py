"""Export labeled Krita paint layers as unapproved, full-canvas PNG candidates."""

from __future__ import annotations

import hashlib
import os
import re
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from .asset_workflow import (
    ProjectPaths,
    WorkflowError,
    atomic_commit_file,
    resolve_candidate_report_target,
    resolve_candidate_target,
    validate_png,
)
from .reference_extraction import encode_rgba_png


LAYER_PREFIX = "AI_STORY_STUDIO_ASSET:"
ASSET_LABEL_PATTERN = re.compile(r"^AI_STORY_STUDIO_ASSET:([a-z0-9][a-z0-9_-]*)$")
LEGACY_EYE_LAYER_IDS = {
    "Left Eye — anatomical left": "left_eye",
    "Right Eye — anatomical right": "right_eye",
    "Left Eyelids — anatomical left": "left_eyelid",
    "Right Eyelids — anatomical right": "right_eyelid",
}


@dataclass(frozen=True)
class CandidateLayer:
    name: str
    node_type: str
    pixel_data: bytes


@dataclass(frozen=True)
class CandidateExportResult:
    exported_asset_ids: tuple[str, ...]
    skipped_layers: tuple[tuple[str, str], ...]
    report_path: Path


@dataclass(frozen=True)
class _PreparedCandidate:
    asset_id: str
    source_layer: str
    width: int
    height: int
    rgba: bytes
    png_bytes: bytes
    transparent_pixels: int
    visible_bounds: tuple[int, int, int, int]
    sha256: str
    target: Path


def _asset_id_for_layer_name(name: str) -> str | None:
    mapped = LEGACY_EYE_LAYER_IDS.get(name)
    if mapped is not None:
        return mapped
    if not name.startswith(LAYER_PREFIX):
        return None
    match = ASSET_LABEL_PATTERN.fullmatch(name)
    if match is None:
        raise WorkflowError(
            "AI STORY STUDIO layer labels must be exactly "
            "'AI_STORY_STUDIO_ASSET:<asset_id>' with no suffix."
        )
    return match.group(1)


def resolve_candidate_asset(name: str, manifest: dict[str, Any]) -> dict[str, Any] | None:
    """Resolve only exact production labels or the four documented eye-layer names."""
    asset_id = _asset_id_for_layer_name(name)
    if asset_id is None:
        return None
    asset = next((entry for entry in manifest["assets"] if entry["id"] == asset_id), None)
    if asset is None:
        raise WorkflowError(f"Candidate layer refers to an asset missing from the manifest: {asset_id}")
    role = asset.get("asset_role", "production_component")
    if role == "reference_only":
        raise WorkflowError(f"{asset_id} is reference-only and cannot be exported as a candidate.")
    if role != "production_component":
        raise WorkflowError(f"{asset_id} does not have a production-component role.")
    if asset.get("status") == "rejected" or asset.get("approval_status") == "rejected":
        raise WorkflowError(f"{asset_id} is rejected and cannot be exported as a candidate.")
    return asset


def _krita_bgra_to_rgba(pixel_data: bytes, width: int, height: int) -> bytes:
    expected_size = width * height * 4
    if width < 1 or height < 1 or len(pixel_data) != expected_size:
        raise WorkflowError("Krita pixel data does not match the full document canvas dimensions.")

    # Krita's 8-bit pixelData buffer is BGRA; PNG output must be RGBA.
    rgba = bytearray(pixel_data)
    rgba[0::4] = pixel_data[2::4]
    rgba[2::4] = pixel_data[0::4]
    return bytes(rgba)


def _alpha_details(rgba: bytes, width: int, height: int) -> tuple[int, tuple[int, int, int, int], bool]:
    transparent_pixels = 0
    min_x, min_y = width, height
    max_x = max_y = -1
    alpha_values = rgba[3::4]
    for index, alpha in enumerate(alpha_values):
        if alpha == 0:
            transparent_pixels += 1
        if alpha:
            x = index % width
            y = index // width
            min_x = min(min_x, x)
            min_y = min(min_y, y)
            max_x = max(max_x, x)
            max_y = max(max_y, y)
    if max_x < 0:
        return transparent_pixels, (0, 0, 0, 0), False
    return transparent_pixels, (min_x, min_y, max_x + 1, max_y + 1), True


def _markdown_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("`", "\\`").replace("\r", " ").replace("\n", " ")


def _render_report(
    source_document: str,
    canvas_size: tuple[int, int],
    prepared: list[_PreparedCandidate],
    skipped: list[tuple[str, str]],
) -> str:
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    lines = [
        "# Richard Hayes — Traced Candidate Export Report",
        "",
        f"- Generated: `{now}`",
        f"- Source Krita document: `{_markdown_cell(source_document)}`",
        f"- Document canvas: `{canvas_size[0]} × {canvas_size[1]} px`",
        "- Export scope: non-production candidates only; source layer pixels were read without scaling.",
        "- Approval: not granted. Manifest approval, production-export, and validation statuses were not changed.",
        "",
        "## Candidate PNGs",
        "",
        "| Asset ID | Source layer | Dimensions | Alpha / visible bounds | SHA-256 | File |",
        "|---|---|---:|---|---|---|",
    ]
    if prepared:
        for item in prepared:
            bounds = ", ".join(str(value) for value in item.visible_bounds)
            lines.append(
                f"| `{item.asset_id}` | `{_markdown_cell(item.source_layer)}` "
                f"| {item.width} × {item.height} | RGBA; {item.transparent_pixels} fully transparent pixels; "
                f"visible bounds ({bounds}) | `{item.sha256}` | `{item.target.name}` |"
            )
    else:
        lines.append("| — | No non-empty eligible layers | — | — | — | — |")
    lines.extend(["", "## Skipped layers", ""])
    if skipped:
        lines.extend(
            f"- `{_markdown_cell(name)}` — {_markdown_cell(reason)}"
            for name, reason in skipped
        )
    else:
        lines.append("- None.")
    lines.extend(
        [
            "",
            "These PNGs are review candidates, not production exports. They do not prove anatomical completeness, "
            "correctness, approval, or production readiness. Review in Krita before using the separate approval "
            "and production-export workflow.",
            "",
        ]
    )
    return "\n".join(lines)


def _write_report(path: Path, content: str) -> None:
    temporary_path: Path | None = None
    try:
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=".traced_candidate_report.", suffix=".tmp", dir=str(path.parent)
        )
        temporary_path = Path(temporary_name)
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as report:
            report.write(content)
            report.flush()
            os.fsync(report.fileno())
        if path.is_symlink():
            raise WorkflowError("Refusing to replace the candidate report through a symbolic link.")
        os.replace(temporary_path, path)
    except OSError as exc:
        raise WorkflowError(f"Candidate export report could not be written: {exc}") from exc
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def export_traced_candidates(
    paths: ProjectPaths,
    manifest: dict[str, Any],
    layers: Iterable[CandidateLayer],
    canvas_width: int,
    canvas_height: int,
    source_document: str,
) -> CandidateExportResult:
    if canvas_width < 1 or canvas_height < 1:
        raise WorkflowError("Krita document canvas dimensions must be positive.")
    if canvas_width * canvas_height > 50_000_000:
        raise WorkflowError("Krita document canvas exceeds the 50-megapixel safety limit.")

    skipped: list[tuple[str, str]] = []
    prepared: list[_PreparedCandidate] = []
    seen_asset_ids: set[str] = set()

    for layer in layers:
        if layer.node_type != "paintlayer":
            skipped.append((layer.name, "not a paint layer"))
            continue
        try:
            asset = resolve_candidate_asset(layer.name, manifest)
        except WorkflowError as exc:
            skipped.append((layer.name, str(exc)))
            continue
        if asset is None:
            skipped.append((layer.name, "no exact production asset label or documented eye-layer name"))
            continue

        asset_id = asset["id"]
        if asset_id in seen_asset_ids:
            raise WorkflowError(f"More than one Krita layer maps to candidate asset {asset_id}.")
        seen_asset_ids.add(asset_id)

        rgba = _krita_bgra_to_rgba(layer.pixel_data, canvas_width, canvas_height)
        transparent_pixels, visible_bounds, has_visible_pixels = _alpha_details(
            rgba, canvas_width, canvas_height
        )
        if not has_visible_pixels:
            skipped.append((layer.name, "layer is empty (all pixels are transparent)"))
            continue
        if transparent_pixels == 0:
            raise WorkflowError(
                f"{asset_id} fills the entire canvas opaquely; refusing a candidate without transparent pixels."
            )

        png_bytes = encode_rgba_png(canvas_width, canvas_height, rgba)
        target = resolve_candidate_target(paths, asset_id)
        prepared.append(
            _PreparedCandidate(
                asset_id=asset_id,
                source_layer=layer.name,
                width=canvas_width,
                height=canvas_height,
                rgba=rgba,
                png_bytes=png_bytes,
                transparent_pixels=transparent_pixels,
                visible_bounds=visible_bounds,
                sha256=hashlib.sha256(png_bytes).hexdigest(),
                target=target,
            )
        )

    for item in prepared:
        if item.target.exists():
            raise FileExistsError(
                f"Candidate already exists; it was not overwritten: {item.target.name}"
            )

    temporary_files: list[Path] = []
    exported_ids: list[str] = []
    committed: list[_PreparedCandidate] = []
    try:
        for item in prepared:
            descriptor, temp_name = tempfile.mkstemp(
                prefix=f".{item.asset_id}.", suffix=".tmp.png", dir=str(item.target.parent)
            )
            os.close(descriptor)
            temp_path = Path(temp_name)
            temporary_files.append(temp_path)
            temp_path.write_bytes(item.png_bytes)
            png_info = validate_png(temp_path)
            if (
                (png_info.width, png_info.height) != (canvas_width, canvas_height)
                or not png_info.has_alpha
                or not png_info.has_transparent_pixels
                or png_info.sha256 != item.sha256
            ):
                raise WorkflowError(f"Candidate PNG integrity check failed for {item.asset_id}.")

        for item, temp_path in zip(prepared, temporary_files):
            atomic_commit_file(temp_path, item.target)
            exported_ids.append(item.asset_id)
            committed.append(item)
        report_path = resolve_candidate_report_target(paths)
        _write_report(
            report_path,
            _render_report(
                source_document,
                (canvas_width, canvas_height),
                prepared,
                skipped,
            ),
        )
    except (OSError, WorkflowError) as exc:
        rollback_errors: list[str] = []
        for item in reversed(committed):
            try:
                if (
                    not item.target.is_symlink()
                    and item.target.is_file()
                    and hashlib.sha256(item.target.read_bytes()).hexdigest() == item.sha256
                ):
                    item.target.unlink()
            except OSError as rollback_error:
                rollback_errors.append(f"{item.target.name}: {rollback_error}")
        if rollback_errors:
            raise WorkflowError(
                f"Candidate export failed ({exc}); rollback was incomplete: "
                + "; ".join(rollback_errors)
            ) from exc
        raise
    finally:
        for temp_path in temporary_files:
            if temp_path.exists():
                temp_path.unlink()

    return CandidateExportResult(tuple(exported_ids), tuple(skipped), report_path)
