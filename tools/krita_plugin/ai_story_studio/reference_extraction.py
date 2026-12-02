"""Extract alpha-matted whole-view references from Richard's flattened PNG sheet."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import statistics
import struct
import tempfile
import zlib
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .asset_workflow import (
    CHARACTER_RELATIVE_PATH,
    REFERENCE_RELATIVE_PATH,
    WORKING_ASSETS_RELATIVE_PATH,
    WorkflowError,
    load_manifest,
    resolve_project_paths,
    save_manifest,
    validate_png,
)


GENERATOR_VERSION = "1.0"
OUTPUT_REPORT_RELATIVE_PATH = (
    CHARACTER_RELATIVE_PATH
    / "puppet"
    / "specifications"
    / "automated_reference_extraction_report.md"
)
FOREGROUND_THRESHOLD = 18
STABILITY_THRESHOLDS = (14, 22, 30)
EDGE_PADDING = 4
ALPHA_TRANSPARENT_DISTANCE = 7
ALPHA_OPAQUE_DISTANCE = 30
MAX_IMAGE_PIXELS = 50_000_000
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


@dataclass(frozen=True)
class ReferenceRegion:
    asset_id: str
    name: str
    source_view: str
    anatomical_side: str | None
    roi: tuple[int, int, int, int]
    canvas_offset: tuple[int, int]


@dataclass(frozen=True)
class Raster:
    width: int
    height: int
    pixels: bytes
    channels: int


@dataclass(frozen=True)
class ExtractedReference:
    region: ReferenceRegion
    source_bbox: tuple[int, int, int, int]
    visible_bbox: tuple[int, int, int, int]
    output_width: int
    output_height: int
    output_sha256: str
    confidence: str
    confidence_score: float
    foreground_pixels: int
    transparent_pixels: int
    visible_pixels: int
    png_bytes: bytes


REFERENCE_REGIONS = (
    ReferenceRegion(
        "reference_front_full_body",
        "Front-facing full-body reference",
        "front-facing full body",
        None,
        (24, 40, 306, 852),
        (268, 473),
    ),
    ReferenceRegion(
        "reference_side_profile_full_body",
        "Side-profile full-body reference",
        "side-profile full body facing right",
        None,
        (345, 40, 530, 851),
        (316, 473),
    ),
    ReferenceRegion(
        "reference_three_quarter_full_body",
        "Three-quarter full-body reference",
        "three-quarter full body",
        None,
        (557, 38, 818, 856),
        (277, 473),
    ),
    ReferenceRegion(
        "reference_expression_neutral",
        "Neutral / concerned facial expression bust",
        "expression reference 1",
        None,
        (825, 45, 1060, 414),
        (290, 180),
    ),
    ReferenceRegion(
        "reference_expression_smile",
        "Mild-smile facial expression bust",
        "expression reference 2",
        None,
        (1060, 45, 1297, 414),
        (290, 180),
    ),
    ReferenceRegion(
        "reference_expression_worried",
        "Sad / worried facial expression bust",
        "expression reference 3",
        None,
        (1297, 45, 1535, 414),
        (290, 180),
    ),
    ReferenceRegion(
        "reference_expression_angry",
        "Angry / frowning facial expression bust",
        "expression reference 4",
        None,
        (824, 460, 1060, 834),
        (290, 180),
    ),
    ReferenceRegion(
        "reference_expression_crying",
        "Crying / distressed facial expression bust",
        "expression reference 5",
        None,
        (1060, 460, 1297, 834),
        (290, 180),
    ),
    ReferenceRegion(
        "reference_expression_startled",
        "Startled / open-mouth facial expression bust",
        "expression reference 6",
        None,
        (1297, 460, 1535, 834),
        (290, 180),
    ),
)


def _read_chunks(payload: bytes) -> list[tuple[bytes, bytes]]:
    if not payload.startswith(PNG_SIGNATURE):
        raise WorkflowError("Richard source is not a PNG image.")
    chunks = []
    offset = len(PNG_SIGNATURE)
    saw_end = False
    while offset + 12 <= len(payload):
        length = struct.unpack_from(">I", payload, offset)[0]
        kind = payload[offset + 4 : offset + 8]
        start = offset + 8
        end = start + length
        chunk_end = end + 4
        if chunk_end > len(payload):
            raise WorkflowError("Source PNG has a truncated chunk.")
        data = payload[start:end]
        expected_crc = struct.unpack_from(">I", payload, end)[0]
        if zlib.crc32(kind + data) & 0xFFFFFFFF != expected_crc:
            raise WorkflowError("Source PNG has a chunk with an invalid CRC.")
        chunks.append((kind, data))
        offset = chunk_end
        if kind == b"IEND":
            if length != 0 or offset != len(payload):
                raise WorkflowError("Source PNG IEND or trailing data is invalid.")
            saw_end = True
            break
    if not saw_end:
        raise WorkflowError("Source PNG is missing its IEND chunk.")
    return chunks


def decode_png(payload: bytes) -> Raster:
    chunks = _read_chunks(payload)
    if not chunks or chunks[0][0] != b"IHDR" or len(chunks[0][1]) != 13:
        raise WorkflowError("Source PNG is missing a valid IHDR chunk.")
    width, height, depth, color_type, compression, filtering, interlace = struct.unpack(
        ">IIBBBBB", chunks[0][1]
    )
    if width < 1 or height < 1 or width * height > MAX_IMAGE_PIXELS:
        raise WorkflowError("Source PNG dimensions are invalid or exceed 50 megapixels.")
    if depth != 8 or color_type not in (2, 6) or compression or filtering or interlace:
        raise WorkflowError("Source must be a non-interlaced 8-bit RGB or RGBA PNG.")
    channels = 3 if color_type == 2 else 4
    stride = width * channels
    expected_size = height * (stride + 1)
    compressed = b"".join(data for kind, data in chunks if kind == b"IDAT")
    try:
        decompressor = zlib.decompressobj()
        decoded = decompressor.decompress(compressed, expected_size + 1)
        if decompressor.unconsumed_tail or len(decoded) > expected_size:
            raise WorkflowError("Source PNG expands beyond its declared dimensions.")
        decoded += decompressor.flush()
    except zlib.error as exc:
        raise WorkflowError("Source PNG image data cannot be decompressed.") from exc
    if len(decoded) != expected_size or not decompressor.eof or decompressor.unused_data:
        raise WorkflowError("Source PNG image data does not match its dimensions.")

    pixels = bytearray(width * height * channels)
    previous = bytearray(stride)
    cursor = 0
    for row in range(height):
        filter_type = decoded[cursor]
        cursor += 1
        scanline = bytearray(decoded[cursor : cursor + stride])
        cursor += stride
        if filter_type > 4:
            raise WorkflowError(f"Source PNG row {row} has an invalid filter.")
        for index in range(stride):
            left = scanline[index - channels] if index >= channels else 0
            above = previous[index]
            upper_left = previous[index - channels] if index >= channels else 0
            if filter_type == 1:
                scanline[index] = (scanline[index] + left) & 0xFF
            elif filter_type == 2:
                scanline[index] = (scanline[index] + above) & 0xFF
            elif filter_type == 3:
                scanline[index] = (scanline[index] + (left + above) // 2) & 0xFF
            elif filter_type == 4:
                base = left + above - upper_left
                distances = (abs(base - left), abs(base - above), abs(base - upper_left))
                predictor = (left, above, upper_left)[distances.index(min(distances))]
                scanline[index] = (scanline[index] + predictor) & 0xFF
        row_start = row * stride
        pixels[row_start : row_start + stride] = scanline
        previous = scanline
    return Raster(width, height, bytes(pixels), channels)


def _chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(
        ">I", zlib.crc32(kind + data) & 0xFFFFFFFF
    )


def encode_rgba_png(width: int, height: int, rgba: bytes) -> bytes:
    if width < 1 or height < 1 or len(rgba) != width * height * 4:
        raise WorkflowError("RGBA buffer dimensions are inconsistent.")
    stride = width * 4
    scanlines = b"".join(
        b"\x00" + rgba[row * stride : (row + 1) * stride] for row in range(height)
    )
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (
        PNG_SIGNATURE
        + _chunk(b"IHDR", header)
        + _chunk(b"IDAT", zlib.compress(scanlines, level=9))
        + _chunk(b"IEND", b"")
    )


def _rgb_at(raster: Raster, x: int, y: int) -> tuple[int, int, int]:
    index = (y * raster.width + x) * raster.channels
    return tuple(raster.pixels[index : index + 3])


def estimate_page_background(raster: Raster) -> tuple[int, int, int]:
    border = []
    for x in range(raster.width):
        border.append(_rgb_at(raster, x, 0))
        border.append(_rgb_at(raster, x, raster.height - 1))
    for y in range(1, raster.height - 1):
        border.append(_rgb_at(raster, 0, y))
        border.append(_rgb_at(raster, raster.width - 1, y))
    return tuple(int(statistics.median(pixel[channel] for pixel in border)) for channel in range(3))


def _distance(rgb: tuple[int, int, int], background: tuple[int, int, int]) -> int:
    return math.isqrt(sum((rgb[channel] - background[channel]) ** 2 for channel in range(3)))


def _foreground_bbox(
    raster: Raster,
    roi: tuple[int, int, int, int],
    background: tuple[int, int, int],
    threshold: int,
) -> tuple[tuple[int, int, int, int], int]:
    left, top, right, bottom = roi
    if left < 0 or top < 0 or right > raster.width or bottom > raster.height or left >= right or top >= bottom:
        raise WorkflowError(f"Reference ROI is outside the source image: {roi}")
    min_x, min_y, max_x, max_y = right, bottom, -1, -1
    count = 0
    threshold_squared = threshold * threshold
    for y in range(top, bottom):
        for x in range(left, right):
            pixel = _rgb_at(raster, x, y)
            distance_squared = sum((pixel[channel] - background[channel]) ** 2 for channel in range(3))
            if distance_squared >= threshold_squared:
                min_x, min_y = min(min_x, x), min(min_y, y)
                max_x, max_y = max(max_x, x), max(max_y, y)
                count += 1
    if max_x < min_x:
        raise WorkflowError(f"No character foreground found in reference ROI {roi}.")
    return (min_x, min_y, max_x + 1, max_y + 1), count


def _confidence(
    measurements: list[tuple[tuple[int, int, int, int], int]]
) -> tuple[str, float]:
    boxes = [item[0] for item in measurements]
    areas = [item[1] for item in measurements]
    bbox_drift = max(
        max(box[index] for box in boxes) - min(box[index] for box in boxes)
        for index in range(4)
    )
    area_drift = (max(areas) - min(areas)) / max(1, max(areas))
    score = max(0.0, min(1.0, 1.0 - 0.045 * bbox_drift - 2.2 * area_drift))
    if bbox_drift <= 4 and area_drift <= 0.08:
        return "high", round(score, 3)
    if bbox_drift <= 10 and area_drift <= 0.2:
        return "medium", round(score, 3)
    return "low", round(score, 3)


def _alpha_for_distance(distance: int) -> int:
    if distance <= ALPHA_TRANSPARENT_DISTANCE:
        return 0
    if distance >= ALPHA_OPAQUE_DISTANCE:
        return 255
    value = (distance - ALPHA_TRANSPARENT_DISTANCE) / (
        ALPHA_OPAQUE_DISTANCE - ALPHA_TRANSPARENT_DISTANCE
    )
    smooth = value * value * (3 - 2 * value)
    return max(0, min(255, round(smooth * 255)))


def extract_region(
    raster: Raster,
    region: ReferenceRegion,
    background: tuple[int, int, int],
) -> ExtractedReference:
    measurements = [
        _foreground_bbox(raster, region.roi, background, threshold)
        for threshold in STABILITY_THRESHOLDS
    ]
    visible_bbox, foreground_pixels = _foreground_bbox(
        raster, region.roi, background, FOREGROUND_THRESHOLD
    )
    min_x, min_y, max_x, max_y = visible_bbox
    crop = (
        max(region.roi[0], min_x - EDGE_PADDING),
        max(region.roi[1], min_y - EDGE_PADDING),
        min(region.roi[2], max_x + EDGE_PADDING),
        min(region.roi[3], max_y + EDGE_PADDING),
    )
    crop_x, crop_y, crop_right, crop_bottom = crop
    width, height = crop_right - crop_x, crop_bottom - crop_y
    rgba = bytearray(width * height * 4)
    transparent_pixels = visible_pixels = 0
    for output_y, source_y in enumerate(range(crop_y, crop_bottom)):
        for output_x, source_x in enumerate(range(crop_x, crop_right)):
            source_index = (source_y * raster.width + source_x) * raster.channels
            output_index = (output_y * width + output_x) * 4
            red, green, blue = raster.pixels[source_index : source_index + 3]
            alpha = _alpha_for_distance(_distance((red, green, blue), background))
            if raster.channels == 4:
                alpha = (alpha * raster.pixels[source_index + 3] + 127) // 255
            rgba[output_index : output_index + 4] = bytes((red, green, blue, alpha))
            transparent_pixels += alpha == 0
            visible_pixels += alpha > 0

    confidence, score = _confidence(measurements)
    png_bytes = encode_rgba_png(width, height, bytes(rgba))
    return ExtractedReference(
        region=region,
        source_bbox=crop,
        visible_bbox=visible_bbox,
        output_width=width,
        output_height=height,
        output_sha256=hashlib.sha256(png_bytes).hexdigest(),
        confidence=confidence,
        confidence_score=score,
        foreground_pixels=foreground_pixels,
        transparent_pixels=transparent_pixels,
        visible_pixels=visible_pixels,
        png_bytes=png_bytes,
    )


def _atomic_write(path: Path, payload: bytes, replace: bool = False) -> None:
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.stem}.", suffix=".tmp", dir=str(path.parent)
    )
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as target:
            target.write(payload)
            target.flush()
            os.fsync(target.fileno())
        if replace:
            os.replace(temporary_path, path)
        else:
            os.link(temporary_path, path)
            temporary_path.unlink()
    except FileExistsError as exc:
        raise WorkflowError(f"Refusing to overwrite an existing generated file: {path.name}") from exc
    except OSError as exc:
        raise WorkflowError(f"Could not write generated reference asset {path.name}: {exc}") from exc
    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def _manifest_asset(
    extracted: ExtractedReference,
    source_relative: str,
    output_relative: str,
    source_sha256: str,
    source_size: tuple[int, int],
    existing: dict[str, Any] | None,
) -> dict[str, Any]:
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if existing is None:
        record = {
            "id": extracted.region.asset_id,
            "character_id": "richard_hayes",
            "component": extracted.region.name,
            "anatomical_side": extracted.region.anatomical_side,
            "source_document": source_relative,
            "source_file": output_relative,
            "exported_file": None,
            "width": extracted.output_width,
            "height": extracted.output_height,
            "image_format": "PNG",
            "transparency": True,
            "status": "working",
            "approval_status": "pending",
            "krita_layer_name": f"AI_STORY_STUDIO_ASSET:{extracted.region.asset_id} | {extracted.region.name}",
            "asset_role": "reference_only",
            "extraction_method": "background-color matte with alpha feathering",
            "extraction_confidence": extracted.confidence,
            "extraction_confidence_score": extracted.confidence_score,
            "source_view": extracted.region.source_view,
            "source_bbox_px": list(extracted.source_bbox),
            "visible_bbox_px": list(extracted.visible_bbox),
            "source_image_dimensions": list(source_size),
            "source_sha256": source_sha256,
            "output_sha256": extracted.output_sha256,
            "canvas_offset": list(extracted.region.canvas_offset),
            "validation_status": "passed",
            "validation_scope": "png_integrity_and_alpha_only",
            "created_at": now,
            "updated_at": now,
            "approved_at": None,
            "exported_at": None,
            "validated_at": now,
            "production_readiness": "reference_only",
            "validation_scope": "png_integrity_and_alpha_only",
        }
        return record

    if existing.get("asset_role") != "reference_only":
        raise WorkflowError(
            f"Manifest ID {extracted.region.asset_id} is already assigned to a non-reference asset."
        )
    if existing.get("approval_status") == "approved" or existing.get("status") in {
        "approved",
        "exported",
        "validated",
    }:
        if existing.get("output_sha256") != extracted.output_sha256:
            raise WorkflowError(
                f"Refusing to replace approved or exported reference asset {extracted.region.asset_id}."
            )
    existing.update(
        component=extracted.region.name,
        source_document=source_relative,
        source_file=output_relative,
        width=extracted.output_width,
        height=extracted.output_height,
        image_format="PNG",
        transparency=True,
        extraction_method="background-color matte with alpha feathering",
        extraction_confidence=extracted.confidence,
        extraction_confidence_score=extracted.confidence_score,
        source_view=extracted.region.source_view,
        source_bbox_px=list(extracted.source_bbox),
        visible_bbox_px=list(extracted.visible_bbox),
        source_image_dimensions=list(source_size),
        source_sha256=source_sha256,
        output_sha256=extracted.output_sha256,
        canvas_offset=list(extracted.region.canvas_offset),
        validation_status="passed",
        validation_scope="png_integrity_and_alpha_only",
        production_readiness="reference_only",
        validated_at=now,
        updated_at=now,
    )
    return existing


def _report_markdown(
    source_relative: str,
    source_sha256: str,
    source_size: tuple[int, int],
    background: tuple[int, int, int],
    items: list[ExtractedReference],
) -> str:
    lines = [
        "# Richard Hayes — Automated Reference Cutout Report",
        "",
        f"- Generated: {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
        f"- Source: `{source_relative}` ({source_size[0]} × {source_size[1]} px)",
        f"- Source SHA-256: `{source_sha256}`",
        f"- Estimated page background RGB: `{background}`",
        "- Algorithm: measured view-specific crop, Euclidean RGB distance from the page background, smooth alpha matte, original RGB retained.",
        "- No resizing, retouching, redraw, AI generation, or hidden anatomy reconstruction was performed.",
        "",
        "## Extracted reference-only PNGs",
        "",
        "| Asset ID | Cutout source bbox (half-open px) | Visible bbox (half-open px) | Canvas offset (px) | Output | Confidence | Transparent pixels | Output SHA-256 |",
        "|---|---:|---:|---:|---:|---|---:|---|",
    ]
    for item in items:
        lines.append(
            f"| `{item.region.asset_id}` | `{item.source_bbox}` | `{item.visible_bbox}` | "
            f"`{item.region.canvas_offset}` | {item.output_width} × {item.output_height} px | {item.confidence} "
            f"({item.confidence_score:.3f}) | {item.transparent_pixels} | `{item.output_sha256}` |"
        )
    lines.extend(
        [
            "",
            "## Interpretation and boundaries",
            "",
            "These are whole-view reference cutouts, not puppet-part PNGs. The three body images remain complete front, profile, and three-quarter views; the six expression images retain their original head, neck/collar, and shoulder/bust context. Transparent pixels replace the cream page outside the cutout. Original foreground RGB values are retained.",
            "The cutouts are not mirrored: the frontal figure retains anatomical right on image-left and anatomical left on image-right. Canvas offsets preserve native source pixels; they do not rescale the cutout.",
            "",
            "The confidence score measures only the stability of the visible-foreground bounding box and area across RGB-distance thresholds 14, 22, and 30. It is not a semantic-segmentation accuracy, character-design approval, or production-readiness score. The chosen bbox uses threshold 18, with four pixels of crop padding. Alpha transitions use distance 7–30.",
            "The matte keeps source RGB intact and does not decontaminate antialiased edge colors; a subtle cream fringe may remain when composited on a very different background. Inspect edges on a checkerboard before any downstream use.",
            "",
            "## Not extracted",
            "",
            "- Independent hair-back/front, head/face, ears, neck, eyes, eyelids, eyebrows, mouth shapes, collar, torso, arms, forearms, hands, trousers, or shoes. Their boundaries run through connected linework or touching/continuous color regions in the flattened source.",
            "- The pen-grip, chest-contact hand, desk-rest/brace hand, writing pose, collapse pose, and hidden shoulder/elbow/wrist overlaps. None are present in the reference sheet; deriving them would fabricate anatomy or pose.",
            "- Props (ledger, pen, key, desk, lamp) are not extracted from this character sheet.",
            "",
            "The generated PNGs are recorded in the manifest as `asset_role=reference_only`, `production_readiness=reference_only`, `status=working`, approval pending, and `validation_status=passed` only for PNG integrity/alpha checks. This technical validation is not art approval or production readiness. The Krita plugin may organize them as reference layers, but the production exporter rejects reference-only assets even if approved. Individual production components still require reviewed construction/reconstruction.",
            "",
            "## Reproducibility",
            "",
            "Run `python -m ai_story_studio.reference_extraction --project-root <repository-root>` with Python 3.10+ and the standard library only. The generator verifies source and output PNG integrity and does not modify the source image.",
            "",
        ]
    )
    return "\n".join(lines)


def extract_reference_assets(project_root: str | Path) -> list[dict[str, Any]]:
    root = Path(project_root).resolve(strict=True)
    source_path = root / REFERENCE_RELATIVE_PATH
    try:
        source_bytes = source_path.read_bytes()
    except OSError as exc:
        raise WorkflowError(f"Richard high-resolution source is not accessible: {source_path}") from exc
    source_sha256 = hashlib.sha256(source_bytes).hexdigest()
    raster = decode_png(source_bytes)
    source_size = (raster.width, raster.height)
    background = estimate_page_background(raster)

    source_relative = REFERENCE_RELATIVE_PATH.as_posix()
    output_directory = root / WORKING_ASSETS_RELATIVE_PATH
    output_directory.mkdir(parents=True, exist_ok=True)
    paths = resolve_project_paths(root)
    manifest = load_manifest(paths)
    existing_by_id = {asset["id"]: asset for asset in manifest["assets"]}
    extracted_items = []
    for region in REFERENCE_REGIONS:
        extracted = extract_region(raster, region, background)
        output_path = output_directory / f"{region.asset_id}.png"
        if output_path.exists():
            existing_bytes = output_path.read_bytes()
            if hashlib.sha256(existing_bytes).hexdigest() != extracted.output_sha256:
                existing = existing_by_id.get(region.asset_id)
                if existing and (
                    existing.get("approval_status") == "approved"
                    or existing.get("status") in {"approved", "exported", "validated"}
                ):
                    raise WorkflowError(
                        f"Refusing to overwrite approved reference file: {output_path.name}"
                    )
                raise WorkflowError(
                    f"Refusing to overwrite a different existing working file: {output_path.name}"
                )
        else:
            _atomic_write(output_path, extracted.png_bytes)
        validated = validate_png(output_path)
        if validated.sha256 != extracted.output_sha256:
            raise WorkflowError(f"Generated PNG did not verify after writing: {output_path.name}")
        canvas_offset = region.canvas_offset
        if canvas_offset[0] + extracted.output_width > 800 or canvas_offset[1] + extracted.output_height > 1800:
            raise WorkflowError(
                f"Reference placement exceeds the existing tracing canvas: {region.asset_id}"
            )
        output_relative = str(output_path.relative_to(root)).replace(os.sep, "/")
        previous = existing_by_id.get(region.asset_id)
        record = _manifest_asset(
            extracted,
            source_relative,
            output_relative,
            source_sha256,
            source_size,
            previous,
        )
        if previous is None:
            manifest["assets"].append(record)
            existing_by_id[region.asset_id] = record
        extracted_items.append(extracted)
        save_manifest(paths, manifest)

    report_path = root / OUTPUT_REPORT_RELATIVE_PATH
    _atomic_write(
        report_path,
        _report_markdown(source_relative, source_sha256, source_size, background, extracted_items).encode("utf-8"),
        replace=True,
    )
    source_after = hashlib.sha256(source_path.read_bytes()).hexdigest()
    if source_after != source_sha256:
        raise WorkflowError("Source image changed during extraction.")
    return [
        {
            "id": item.region.asset_id,
            "name": item.region.name,
            "source_bbox": item.source_bbox,
            "visible_bbox": item.visible_bbox,
            "size": (item.output_width, item.output_height),
            "confidence": item.confidence,
            "confidence_score": item.confidence_score,
            "transparent_pixels": item.transparent_pixels,
            "sha256": item.output_sha256,
            "path": str((output_directory / f"{item.region.asset_id}.png").relative_to(root)).replace(os.sep, "/"),
        }
        for item in extracted_items
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project-root",
        type=Path,
        default=Path(__file__).resolve().parents[3],
        help="AI STORY STUDIO repository root (defaults to the current checkout)",
    )
    arguments = parser.parse_args(argv)
    results = extract_reference_assets(arguments.project_root)
    for item in results:
        print(
            f"{item['id']}: {item['size'][0]}x{item['size'][1]} "
            f"confidence={item['confidence']} ({item['confidence_score']:.3f}) "
            f"{item['path']}"
        )
    print(f"Extracted {len(results)} reference-only PNGs; no puppet-part art was created.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
