"""Build registered, provisional Richard puppet layers from the visible front view.

The source pixels remain raster. Editable SVG clip paths define each component;
occluded anatomy and action poses are deliberately not invented.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import os
import re
import sys
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .asset_workflow import (
    CHARACTER_RELATIVE_PATH,
    ProjectPaths,
    WorkflowError,
    load_manifest,
    save_manifest,
    validate_png,
)
from .reference_extraction import decode_png, encode_rgba_png


RECONSTRUCTION_DIRECTORY = CHARACTER_RELATIVE_PATH / "puppet" / "reconstruction"
SOURCE_REFERENCE_RELATIVE_PATH = (
    CHARACTER_RELATIVE_PATH / "puppet" / "source_layers" / "reference_front_full_body.png"
)
CANVAS_SIZE = (800, 1800)
CANVAS_OFFSET = (268, 473)
SOURCE_CROP_ORIGIN = (33, 43)
SOURCE_IMAGE_RELATIVE_PATH = (
    CHARACTER_RELATIVE_PATH / "reference" / "richard_hayes_reference_sheet_hires.png"
)
SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", XLINK_NS)


@dataclass(frozen=True)
class ComponentSpec:
    asset_id: str
    label: str
    side: str | None
    includes: tuple[tuple[tuple[float, float], ...], ...]
    excludes: tuple[tuple[tuple[float, float], ...], ...] = ()
    overlap_note: str = "Source-visible pixels only; no hidden anatomy is synthesized."
    pivot: tuple[float, float] | None = None


def _poly(*points: tuple[float, float]) -> tuple[tuple[float, float], ...]:
    return tuple(points)


# Coordinates are relative to the 270 x 804 px extracted front-view raster.
# They are conservative vector segmentation masks, not measured anatomy.
COMPONENTS = (
    ComponentSpec(
        "hair_back", "Back hair (visible silhouette)", None,
        (_poly((49, 30), (60, 16), (74, 9), (89, 6), (109, 2), (130, 4), (151, 9),
               (171, 13), (190, 31), (208, 54), (219, 80), (214, 106), (202, 119),
               (194, 89), (186, 72), (168, 59), (147, 53), (122, 53), (99, 60),
               (81, 76), (65, 103), (53, 121), (45, 99), (43, 69)),),
        overlap_note="Rear/side hair silhouette is inferred from visible contour; hidden rear volume is not constructed.",
        pivot=(135, 174),
    ),
    ComponentSpec(
        "hair_front", "Front hair (visible cap)", None,
        (_poly((70, 56), (74, 30), (88, 14), (108, 6), (131, 7), (151, 12),
               (169, 20), (188, 39), (202, 60), (192, 65), (178, 57), (164, 47),
               (150, 40), (136, 37), (119, 41), (104, 37), (91, 40), (81, 52)),),
        overlap_note="Front cap mask follows visible raster hair; no missing hair strands are drawn.",
        pivot=(135, 174),
    ),
    ComponentSpec(
        "head", "Head, ears and face base", None,
        (_poly((77, 43), (92, 33), (111, 32), (130, 35), (151, 31), (174, 35),
               (190, 45), (194, 72), (202, 83), (198, 113), (189, 133), (177, 151),
               (163, 165), (144, 173), (124, 171), (105, 163), (91, 148), (81, 132),
               (71, 116), (68, 91), (75, 79)),),
        excludes=(
            _poly((70, 56), (74, 30), (88, 14), (108, 6), (131, 7), (151, 12),
                  (169, 20), (188, 39), (202, 60), (192, 65), (178, 57), (164, 47),
                  (150, 40), (136, 37), (119, 41), (104, 37), (91, 40), (81, 52)),
            _poly((90, 78), (102, 74), (118, 76), (121, 84), (115, 91), (100, 91), (91, 86)),
            _poly((151, 76), (168, 74), (181, 79), (180, 87), (170, 92), (155, 89), (149, 83)),
            _poly((110, 137), (123, 134), (141, 135), (155, 139), (151, 147), (135, 150), (119, 148)),
        ),
        pivot=(135, 174),
    ),
    ComponentSpec(
        "left_eyebrow", "Left eyebrow (anatomical left / image-right)", "left",
        (_poly((151, 70), (162, 65), (176, 67), (184, 72), (180, 77), (168, 73), (157, 75)),),
        pivot=(168, 72),
    ),
    ComponentSpec(
        "right_eyebrow", "Right eyebrow (anatomical right / image-left)", "right",
        (_poly((86, 72), (96, 66), (111, 66), (121, 71), (117, 76), (104, 73), (91, 77)),),
        pivot=(104, 72),
    ),
    ComponentSpec(
        "left_eye", "Left eye (anatomical left / image-right)", "left",
        (_poly((151, 83), (160, 79), (171, 79), (180, 84), (177, 90), (169, 94), (159, 92), (152, 88)),),
        pivot=(165, 87),
    ),
    ComponentSpec(
        "right_eye", "Right eye (anatomical right / image-left)", "right",
        (_poly((90, 83), (98, 79), (109, 79), (118, 83), (118, 89), (110, 94), (100, 93), (92, 89)),),
        pivot=(104, 87),
    ),
    ComponentSpec(
        "left_eyelid", "Left eyelid (anatomical left / image-right)", "left",
        (_poly((150, 77), (164, 74), (180, 79), (184, 88), (177, 95), (165, 97),
               (153, 93), (148, 85)),),
        overlap_note="Approximate eye-socket overlay from the neutral reference, not a blink-ready lid rig.",
        pivot=(165, 87),
    ),
    ComponentSpec(
        "right_eyelid", "Right eyelid (anatomical right / image-left)", "right",
        (_poly((87, 78), (101, 74), (116, 77), (122, 85), (117, 94), (105, 97),
               (93, 94), (87, 87)),),
        overlap_note="Approximate eye-socket overlay from the neutral reference, not a blink-ready lid rig.",
        pivot=(104, 87),
    ),
    ComponentSpec(
        "mouth_resting", "Resting mouth (source expression)", None,
        (_poly((111, 137), (123, 133), (138, 134), (154, 138), (152, 145),
               (141, 149), (126, 149), (115, 145)),),
        overlap_note="Single source expression crop; not a speech/viseme set.",
        pivot=(135, 143),
    ),
    ComponentSpec(
        "neck", "Neck (visible)", None,
        (_poly((103, 146), (118, 156), (136, 160), (157, 152), (171, 143),
               (175, 181), (165, 202), (145, 211), (124, 205), (108, 188)),),
        overlap_note="Neck pixel region only; overlap under head and collar is retained where visible.",
        pivot=(137, 183),
    ),
    ComponentSpec(
        "shirt_collar", "Shirt and collar (visible)", None,
        (
            _poly((100, 158), (112, 166), (125, 178), (136, 198), (130, 210),
                  (118, 198), (108, 186), (102, 174)),
            _poly((162, 165), (175, 155), (176, 181), (171, 196), (159, 207),
                  (149, 211), (136, 198), (147, 179)),
        ),
        overlap_note="Collar flaps segmented separately from the shirt front; neck overlap remains estimated.",
        pivot=(137, 207),
    ),
    ComponentSpec(
        "shirt_front", "Shirt front (visible)", None,
        (_poly((111, 190), (126, 201), (137, 216), (149, 202), (166, 189),
               (172, 253), (165, 285), (137, 300), (109, 282), (106, 238)),),
        overlap_note="Visible shirt panel only; it does not reconstruct the back of the shirt.",
        pivot=(137, 247),
    ),
    ComponentSpec(
        "torso_cardigan", "Torso and cardigan body", None,
        (_poly((83, 171), (101, 162), (111, 183), (128, 207), (139, 218),
               (150, 205), (174, 165), (192, 174), (215, 187), (220, 227),
               (222, 417), (213, 441), (180, 450), (88, 445), (54, 435),
               (49, 400), (50, 222), (61, 190)),),
        excludes=(
            _poly((100, 164), (116, 171), (128, 190), (139, 213), (149, 194),
                  (164, 174), (177, 162), (178, 238), (171, 281), (139, 301),
                  (107, 282), (101, 233)),
        ),
        overlap_note="Central cardigan shell only; sleeve and shirt masks are separate. Shoulder occlusion is reconstructed only as overlap.",
        pivot=(137, 440),
    ),
    ComponentSpec(
        "right_upper_arm", "Right upper arm (anatomical right / image-left)", "right",
        (_poly((47, 183), (65, 181), (83, 192), (78, 230), (72, 278), (77, 333),
               (75, 354), (58, 354), (48, 343), (39, 300), (42, 260), (30, 255),
               (18, 278), (8, 330), (7, 354)),),
        overlap_note="Upper sleeve segmentation boundary at y≈340 px is estimated; no elbow anatomy is visible.",
        pivot=(61, 207),
    ),
    ComponentSpec(
        "left_upper_arm", "Left upper arm (anatomical left / image-right)", "left",
        (_poly((189, 182), (207, 183), (225, 203), (256, 226), (263, 280),
               (260, 340), (250, 350), (221, 355), (202, 354), (194, 342),
               (196, 285), (190, 225)),),
        overlap_note="Upper sleeve segmentation boundary at y≈340 px is estimated; no elbow anatomy is visible.",
        pivot=(210, 207),
    ),
    ComponentSpec(
        "right_forearm", "Right forearm (anatomical right / image-left)", "right",
        (_poly((6, 331), (78, 330), (80, 389), (79, 431), (72, 447),
               (49, 445), (41, 431), (7, 431)),),
        overlap_note="Lower sleeve region with an estimated elbow boundary and 8 px overlap; no bend pose is sourced.",
        pivot=(59, 340),
    ),
    ComponentSpec(
        "left_forearm", "Left forearm (anatomical left / image-right)", "left",
        (_poly((192, 330), (262, 331), (263, 431), (222, 447), (198, 445),
               (192, 432)),),
        overlap_note="Lower sleeve region with an estimated elbow boundary and 8 px overlap; no bend pose is sourced.",
        pivot=(211, 340),
    ),
    ComponentSpec(
        "right_hand", "Right hand (anatomical right / image-left)", "right",
        (_poly((46, 439), (72, 439), (78, 462), (79, 483), (70, 506),
               (60, 511), (48, 501), (42, 476)),),
        overlap_note="Visible hanging hand only; writing pen grip and chest-contact poses are not reconstructed.",
        pivot=(59, 445),
    ),
    ComponentSpec(
        "left_hand", "Left hand (anatomical left / image-right)", "left",
        (_poly((199, 439), (225, 439), (230, 464), (229, 485), (218, 506),
               (208, 511), (197, 501), (192, 476)),),
        overlap_note="Visible hanging hand only; desk-rest and desk-brace poses are not reconstructed.",
        pivot=(211, 445),
    ),
    ComponentSpec(
        "trousers", "Trousers waist and upper seat", None,
        (_poly((80, 432), (218, 431), (217, 493), (190, 504), (137, 494),
               (83, 501)),),
        excludes=(
            _poly((48, 438), (79, 438), (81, 505), (54, 504)),
            _poly((219, 438), (244, 438), (242, 505), (217, 505)),
        ),
        pivot=(137, 482),
    ),
    ComponentSpec(
        "right_leg", "Right trouser leg (anatomical right / image-left)", "right",
        (_poly((82, 482), (136, 482), (130, 558), (128, 651), (136, 744),
               (124, 756), (95, 750), (85, 735), (87, 650), (81, 561)),),
        overlap_note="Visible straight leg only. No knee hinge geometry is sourced.",
        pivot=(109, 621),
    ),
    ComponentSpec(
        "left_leg", "Left trouser leg (anatomical left / image-right)", "left",
        (_poly((137, 482), (199, 482), (202, 558), (199, 650), (205, 737),
               (193, 754), (164, 757), (151, 746), (156, 650), (148, 558)),),
        overlap_note="Visible straight leg only. No knee hinge geometry is sourced.",
        pivot=(177, 621),
    ),
    ComponentSpec(
        "right_shoe", "Right shoe (anatomical right / image-left)", "right",
        (_poly((69, 738), (113, 744), (119, 762), (113, 786), (97, 799),
               (54, 800), (36, 790), (39, 775), (52, 754)),),
        pivot=(80, 750),
    ),
    ComponentSpec(
        "left_shoe", "Left shoe (anatomical left / image-right)", "left",
        (_poly((157, 744), (197, 739), (217, 754), (230, 779), (228, 792),
               (208, 800), (165, 797), (151, 783), (151, 762)),),
        pivot=(190, 750),
    ),
)


def _point_inside(point_x: float, point_y: float, polygon: tuple[tuple[float, float], ...]) -> bool:
    inside = False
    previous_x, previous_y = polygon[-1]
    for current_x, current_y in polygon:
        if (current_y > point_y) != (previous_y > point_y):
            crossing_x = (previous_x - current_x) * (point_y - current_y) / (
                previous_y - current_y
            ) + current_x
            if point_x < crossing_x:
                inside = not inside
        previous_x, previous_y = current_x, current_y
    return inside


def _component_pixels(source, spec: ComponentSpec) -> bytes:
    output_width, output_height = CANVAS_SIZE
    source_channels = source.channels
    if source_channels not in (3, 4):
        raise WorkflowError("The front-view reference must be RGB or RGBA.")
    source_rgba = bytearray(source.width * source.height * 4)
    for index in range(source.width * source.height):
        source_index = index * source_channels
        target_index = index * 4
        source_rgba[target_index : target_index + 3] = source.pixels[source_index : source_index + 3]
        source_rgba[target_index + 3] = source.pixels[source_index + 3] if source_channels == 4 else 255

    canvas = bytearray(output_width * output_height * 4)
    offset_x, offset_y = CANVAS_OFFSET
    source_min_x = max(0, int(min(x for polygon in spec.includes for x, _ in polygon)))
    source_min_y = max(0, int(min(y for polygon in spec.includes for _, y in polygon)))
    source_max_x = min(source.width, int(max(x for polygon in spec.includes for x, _ in polygon)) + 1)
    source_max_y = min(source.height, int(max(y for polygon in spec.includes for _, y in polygon)) + 1)
    for source_y in range(source_min_y, source_max_y):
        for source_x in range(source_min_x, source_max_x):
            if not any(_point_inside(source_x + 0.5, source_y + 0.5, polygon) for polygon in spec.includes):
                continue
            if any(_point_inside(source_x + 0.5, source_y + 0.5, polygon) for polygon in spec.excludes):
                continue
            source_index = (source_y * source.width + source_x) * 4
            if not source_rgba[source_index + 3]:
                continue
            target_index = ((source_y + offset_y) * output_width + source_x + offset_x) * 4
            canvas[target_index : target_index + 4] = source_rgba[source_index : source_index + 4]
    return bytes(canvas)


def _path_data(polygons: tuple[tuple[tuple[float, float], ...], ...], dx: int, dy: int) -> str:
    paths = []
    for polygon in polygons:
        points = list(polygon)
        if not points:
            continue
        commands = [f"M {points[0][0] + dx:.2f} {points[0][1] + dy:.2f}"]
        commands.extend(f"L {x + dx:.2f} {y + dy:.2f}" for x, y in points[1:])
        commands.append("Z")
        paths.append(" ".join(commands))
    return " ".join(paths)


def _mask_bounds(spec: ComponentSpec) -> tuple[int, int, int, int]:
    points = [point for polygon in spec.includes for point in polygon]
    return (
        int(min(x for x, _ in points)),
        int(min(y for _, y in points)),
        int(max(x for x, _ in points)) + 1,
        int(max(y for _, y in points)) + 1,
    )


def build_svg(source_png: bytes) -> bytes:
    width, height = CANVAS_SIZE
    root = ET.Element(
        f"{{{SVG_NS}}}svg",
        {
            "width": str(width),
            "height": str(height),
            "viewBox": f"0 0 {width} {height}",
            "data-provenance": "provisional source-raster segmentation with editable vector clip paths",
            "data-approval": "pending",
        },
    )
    defs = ET.SubElement(root, f"{{{SVG_NS}}}defs")
    source_image = ET.SubElement(
        defs,
        f"{{{SVG_NS}}}image",
        {
            "id": "richard-front-source",
            "x": str(CANVAS_OFFSET[0]),
            "y": str(CANVAS_OFFSET[1]),
            "width": "270",
            "height": "804",
            "preserveAspectRatio": "none",
            f"{{{XLINK_NS}}}href": "data:image/png;base64," + base64.b64encode(source_png).decode("ascii"),
        },
    )
    source_image.set("data-source", SOURCE_REFERENCE_RELATIVE_PATH.as_posix())
    for spec in COMPONENTS:
        clip = ET.SubElement(
            defs,
            f"{{{SVG_NS}}}clipPath",
            {"id": f"clip-{spec.asset_id}", "clipPathUnits": "userSpaceOnUse"},
        )
        d = _path_data(spec.includes, *CANVAS_OFFSET)
        if spec.excludes:
            d += " " + _path_data(spec.excludes, *CANVAS_OFFSET)
        ET.SubElement(clip, f"{{{SVG_NS}}}path", {"d": d, "clip-rule": "evenodd", "fill-rule": "evenodd"})

    for spec in COMPONENTS:
        group = ET.SubElement(
            root,
            f"{{{SVG_NS}}}g",
            {
                "id": spec.asset_id,
                "data-label": spec.label,
                "data-anatomical-side": spec.side or "none",
                "data-source-status": "visible-source-pixels-segmented",
                "data-overlap-note": spec.overlap_note,
                "data-pivot-status": "reconstructed_estimate" if spec.pivot else "not_assigned",
                "data-pivot-source": "visible-front-view estimate; not directly measured",
                "data-pivot-x": f"{spec.pivot[0] + CANVAS_OFFSET[0]:.1f}" if spec.pivot else "",
                "data-pivot-y": f"{spec.pivot[1] + CANVAS_OFFSET[1]:.1f}" if spec.pivot else "",
                "clip-path": f"url(#clip-{spec.asset_id})",
            },
        )
        ET.SubElement(
            group,
            f"{{{SVG_NS}}}use",
            {
                f"{{{XLINK_NS}}}href": "#richard-front-source",
                "href": "#richard-front-source",
            },
        )

    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _safe_write_new(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() or path.is_symlink():
        raise FileExistsError(f"Reconstruction output already exists; refusing overwrite: {path.name}")
    descriptor, temp_name = tempfile.mkstemp(prefix=f".{path.stem}.", suffix=".tmp", dir=path.parent)
    temp = Path(temp_name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temp, path)
    except FileExistsError:
        raise FileExistsError(f"Reconstruction output already exists; refusing overwrite: {path.name}")
    except OSError as exc:
        raise WorkflowError(f"Could not safely create reconstruction output {path.name}: {exc}") from exc
    finally:
        if temp.exists():
            temp.unlink()


def _update_manifest(paths: ProjectPaths, svg_path: Path, layer_info: list[dict[str, Any]]) -> None:
    manifest = load_manifest(paths)
    existing_assets = {asset["id"]: asset for asset in manifest["assets"]}
    for spec in COMPONENTS:
        asset = existing_assets.get(spec.asset_id)
        if asset is None:
            continue
        if asset.get("asset_role") == "reference_only":
            raise WorkflowError(f"Cannot replace the role of reference-only asset {spec.asset_id}.")
        if asset.get("approval_status") == "approved" or asset.get("status") in {
            "approved", "exported", "validated",
        }:
            raise WorkflowError(
                f"Refusing to replace production-ready manifest record {spec.asset_id}."
            )
    asset_by_id = {asset["id"]: asset for asset in manifest["assets"]}
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    source_sha256 = hashlib.sha256((paths.root / SOURCE_IMAGE_RELATIVE_PATH).read_bytes()).hexdigest()
    source_view_sha256 = hashlib.sha256(
        (paths.root / SOURCE_REFERENCE_RELATIVE_PATH).read_bytes()
    ).hexdigest()
    for item in layer_info:
        asset_id = item["asset_id"]
        asset = asset_by_id.get(asset_id)
        if asset is None:
            asset = {
                "id": asset_id,
                "character_id": "richard_hayes",
                "component": item["label"],
                "anatomical_side": item["side"],
                "source_document": SOURCE_IMAGE_RELATIVE_PATH.as_posix(),
                "source_file": None,
                "exported_file": None,
                "width": None,
                "height": None,
                "image_format": None,
                "transparency": None,
                "status": "planned",
                "approval_status": "pending",
                "validation_status": "not_run",
                "krita_layer_name": f"AI_STORY_STUDIO_ASSET:{asset_id} | {item['label']}",
                "created_at": now,
                "updated_at": now,
                "approved_at": None,
                "exported_at": None,
                "validated_at": None,
            }
            manifest["assets"].append(asset)
            asset_by_id[asset_id] = asset
        if asset.get("asset_role") == "reference_only":
            raise WorkflowError(f"Cannot replace the role of reference-only asset {asset_id}.")
        if asset["approval_status"] == "approved" or asset["status"] in {
            "approved", "exported", "validated",
        }:
            raise WorkflowError(f"Refusing to replace production-ready manifest record {asset_id}.")
        asset.update(
            component=item["label"],
            anatomical_side=item["side"],
            source_document=SOURCE_IMAGE_RELATIVE_PATH.as_posix(),
            source_sha256=source_sha256,
            source_view_file=SOURCE_REFERENCE_RELATIVE_PATH.as_posix(),
            source_view_sha256=source_view_sha256,
            source_file=item["source_file"],
            reconstruction_svg=str(svg_path.relative_to(paths.root)).replace(os.sep, "/"),
            output_sha256=item["sha256"],
            reconstruction_method="editable SVG clip path over original extracted front-view pixels",
            provenance_status="provisional_visible_source_segmentation",
            reconstruction_notes=item["overlap_note"],
            width=CANVAS_SIZE[0],
            height=CANVAS_SIZE[1],
            image_format="PNG",
            transparency=True,
            status="working",
            approval_status="pending",
            validation_status="passed",
            validation_scope="png_integrity_alpha_dimensions_and_canvas_registration",
            production_readiness="provisional_reconstruction_not_approved",
            canvas_offset_px=[0, 0],
            source_crop_origin_px=list(SOURCE_CROP_ORIGIN),
            source_crop_dimensions_px=[270, 804],
            canvas_registration_offset_px=list(CANVAS_OFFSET),
            source_mask_bounds_px=item["source_mask_bounds_px"],
            source_image_mask_bounds_px=item["source_image_mask_bounds_px"],
            canvas_mask_bounds_px=item["canvas_mask_bounds_px"],
            pivot_estimate_status="reconstructed_estimate" if item["pivot_source_px"] else "not_assigned",
            pivot_estimate_source_px=item["pivot_source_px"],
            pivot_estimate_canvas_px=item["pivot_canvas_px"],
            reconstruction_confidence="low_to_medium_visual_segmentation",
            updated_at=now,
            validated_at=now,
            approved_at=None,
            exported_at=None,
        )
        asset.pop("source_crop_offset_px", None)
    save_manifest(paths, manifest)


def generate_reconstruction(paths: ProjectPaths, revision: str | None = None) -> list[dict[str, Any]]:
    source_path = paths.root / SOURCE_REFERENCE_RELATIVE_PATH
    if source_path.is_symlink() or not source_path.is_file():
        raise WorkflowError(f"Front-view source reference is missing or unsafe: {source_path}")
    source_png = source_path.read_bytes()
    source = decode_png(source_png)
    if (source.width, source.height) != (270, 804):
        raise WorkflowError(
            f"Front-view source dimensions changed; expected 270 × 804, got {source.width} × {source.height}."
        )
    manifest = load_manifest(paths)
    if revision is not None and not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", revision):
        raise WorkflowError(f"Unsafe reconstruction revision name: {revision!r}")
    output_dir = paths.puppet_root / "reconstruction"
    if revision is not None:
        output_dir = output_dir / revision
    output_dir.mkdir(parents=True, exist_ok=True)
    if output_dir.is_symlink() or not output_dir.resolve(strict=True).is_relative_to(paths.puppet_root.resolve(strict=True)):
        raise WorkflowError("Reconstruction output directory resolves outside puppet/.")
    svg_path = output_dir / "richard_hayes_puppet_reconstruction.svg"
    report_path = output_dir / "README.md"
    outputs = [svg_path, report_path]
    outputs.append(output_dir / "richard_hayes_reconstruction.ora")
    outputs.extend(output_dir / f"{spec.asset_id}.png" for spec in COMPONENTS)
    existing = [path.name for path in outputs if path.exists() or path.is_symlink()]
    if existing:
        raise FileExistsError(
            "Reconstruction output already exists; no files were replaced: " + ", ".join(existing)
        )

    layer_info = []
    created: list[Path] = []
    try:
        _safe_write_new(svg_path, build_svg(source_png))
        created.append(svg_path)
        for spec in COMPONENTS:
            pixels = _component_pixels(source, spec)
            payload = encode_rgba_png(*CANVAS_SIZE, pixels)
            target = output_dir / f"{spec.asset_id}.png"
            _safe_write_new(target, payload)
            created.append(target)
            validation = validate_png(target)
            if (
                validation.width != CANVAS_SIZE[0]
                or validation.height != CANVAS_SIZE[1]
                or not validation.has_alpha
                or not validation.has_visible_pixels
                or not validation.has_transparent_pixels
            ):
                raise WorkflowError(f"Reconstruction PNG failed RGBA/canvas validation: {target.name}")
            layer_info.append(
                {
                    "asset_id": spec.asset_id,
                    "label": spec.label,
                    "side": spec.side,
                    "source_file": str(target.relative_to(paths.root)).replace(os.sep, "/"),
                    "sha256": validation.sha256,
                    "visible_pixels": True,
                    "overlap_note": spec.overlap_note,
                    "source_mask_bounds_px": list(_mask_bounds(spec)),
                    "source_image_mask_bounds_px": [
                        _mask_bounds(spec)[0] + SOURCE_CROP_ORIGIN[0],
                        _mask_bounds(spec)[1] + SOURCE_CROP_ORIGIN[1],
                        _mask_bounds(spec)[2] + SOURCE_CROP_ORIGIN[0],
                        _mask_bounds(spec)[3] + SOURCE_CROP_ORIGIN[1],
                    ],
                    "canvas_mask_bounds_px": [
                        _mask_bounds(spec)[0] + CANVAS_OFFSET[0],
                        _mask_bounds(spec)[1] + CANVAS_OFFSET[1],
                        _mask_bounds(spec)[2] + CANVAS_OFFSET[0],
                        _mask_bounds(spec)[3] + CANVAS_OFFSET[1],
                    ],
                    "pivot_source_px": [
                        spec.pivot[0] + SOURCE_CROP_ORIGIN[0],
                        spec.pivot[1] + SOURCE_CROP_ORIGIN[1],
                    ] if spec.pivot else None,
                    "pivot_canvas_px": [
                        spec.pivot[0] + CANVAS_OFFSET[0],
                        spec.pivot[1] + CANVAS_OFFSET[1],
                    ] if spec.pivot else None,
                }
            )
        report = _render_report(paths, source_png, svg_path, layer_info)
        _write_ora(output_dir / "richard_hayes_reconstruction.ora", source_png, layer_info, paths)
        created.append(output_dir / "richard_hayes_reconstruction.ora")
        _safe_write_new(report_path, report)
        created.append(report_path)
        _update_manifest(paths, svg_path, layer_info)
    except Exception:
        for path in reversed(created):
            if path.exists() and not path.is_symlink():
                path.unlink()
        raise
    return layer_info


def _render_report(paths: ProjectPaths, source_png: bytes, svg_path: Path, layers: list[dict[str, Any]]) -> bytes:
    source = decode_png(source_png)
    original_reference = paths.root / SOURCE_IMAGE_RELATIVE_PATH
    lines = [
        "# Richard Hayes — Procedural Puppet Reconstruction (Provisional)",
        "",
        "- Purpose: registered working layers for construction and animation layout; not approved production artwork.",
        f"- Source view: `{SOURCE_REFERENCE_RELATIVE_PATH.as_posix()}` ({source.width} × {source.height} px).",
        f"- Source image: `{SOURCE_IMAGE_RELATIVE_PATH.as_posix()}`; SHA-256 `{hashlib.sha256(original_reference.read_bytes()).hexdigest()}`.",
        f"- Canvas: {CANVAS_SIZE[0]} × {CANVAS_SIZE[1]} px; source crop placed without scaling at `{CANVAS_OFFSET}`.",
        f"- Method: original antialiased RGB pixels are clipped by editable SVG vector paths. The source crop origin is `{SOURCE_CROP_ORIGIN}` in the high-resolution sheet; its canvas placement is `{CANVAS_OFFSET}`. Each PNG uses the same full-canvas registration.",
        "- Geometry: estimated from the visible front view; joint boundaries are provisional, not measured landmarks.",
        "- Reconstruction: no hidden anatomy, writing grip, chest-contact pose, desk-rest/brace pose, or collapse pose is synthesized.",
        "- Human approval remains pending. PNG validation covers decoding, RGBA alpha, dimensions and non-empty transparency only.",
        "",
        f"SVG master: `{svg_path.name}`",
        "",
        "| Asset | Source-derived visible part | Side | Source mask bbox (sheet px) | Canvas mask bbox (px) | Output | SHA-256 |",
        "|---|---|---|---:|---:|---|---|",
    ]
    for item in layers:
        lines.append(
            f"| `{item['asset_id']}` | {item['label']} | {item['side'] or 'not applicable'} "
            f"| `{tuple(item['source_image_mask_bounds_px'])}` | `{tuple(item['canvas_mask_bounds_px'])}` "
            f"| `{Path(item['source_file']).name}` ({CANVAS_SIZE[0]} × {CANVAS_SIZE[1]}) "
            f"| `{item['sha256']}` |"
        )
    lines.extend(
        [
            "",
            "## Limitations and required validation",
            "",
            "- Layer masks are conservative polygon segmentations over the reference raster, not newly authored vector character art. The embedded source artwork remains raster.",
            "- The elbow, shoulder, wrist, waist and knee split positions are provisional. Mask overlap preserves only source-visible pixels and does not create complete hidden joints.",
            "- Facial feature masks are approximate source excerpts; eye/lid masks are not production blink controls.",
            "- The front-view hanging hands are not suitable for ledger writing, pen grip, chest clutch, desk contact or collapse.",
            "- Inspect at the final render scale, check cut boundaries and test rotations before any production export. Keep the saved source KRA and original references unchanged.",
            "",
        ]
    )
    return "\n".join(lines).encode("utf-8")


def _write_ora(ora_path: Path, source_png: bytes, layers: list[dict[str, Any]], paths: ProjectPaths) -> None:
    source = decode_png(source_png)
    source_canvas = bytearray(CANVAS_SIZE[0] * CANVAS_SIZE[1] * 4)
    rgba = bytearray(source.width * source.height * 4)
    for index in range(source.width * source.height):
        source_index = index * source.channels
        rgba_index = index * 4
        rgba[rgba_index : rgba_index + 3] = source.pixels[source_index : source_index + 3]
        rgba[rgba_index + 3] = source.pixels[source_index + 3] if source.channels == 4 else 255
    for y in range(source.height):
        from_index = y * source.width * 4
        to_index = ((y + CANVAS_OFFSET[1]) * CANVAS_SIZE[0] + CANVAS_OFFSET[0]) * 4
        source_canvas[to_index : to_index + source.width * 4] = rgba[from_index : from_index + source.width * 4]
    guide_png = encode_rgba_png(*CANVAS_SIZE, bytes(source_canvas))

    stack = ET.Element(
        "image",
        {
            "version": "0.0.1",
            "w": str(CANVAS_SIZE[0]),
            "h": str(CANVAS_SIZE[1]),
            "name": "Richard Hayes — provisional reconstruction",
        },
    )
    root_stack = ET.SubElement(stack, "stack")
    group = ET.SubElement(
        root_stack,
        "stack",
        {"name": "PROVISIONAL RECONSTRUCTION — review required", "visibility": "visible", "opacity": "1.0", "composite-op": "svg:src-over"},
    )
    for index, item in enumerate(reversed(layers)):
        ET.SubElement(
            group,
            "layer",
            {
                "name": f"AI_STORY_STUDIO_ASSET:{item['asset_id']} | {item['label']}",
                "src": f"data/layer{index:03d}.png",
                "visibility": "visible",
                "opacity": "1.0",
                "composite-op": "svg:src-over",
                "x": "0",
                "y": "0",
            },
        )
    ET.SubElement(
        root_stack,
        "layer",
        {
            "name": "REFERENCE ONLY — front full-body source (locked by convention)",
            "src": "data/reference.png",
            "visibility": "hidden",
            "opacity": "1.0",
            "composite-op": "svg:src-over",
            "x": "0",
            "y": "0",
        },
    )
    merged = encode_rgba_png(*CANVAS_SIZE, bytes(source_canvas))
    thumbnail = encode_rgba_png(128, 288, bytes(128 * 288 * 4))

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("mimetype", "image/openraster", compress_type=zipfile.ZIP_STORED)
        archive.writestr("stack.xml", ET.tostring(stack, encoding="utf-8", xml_declaration=True))
        archive.writestr("mergedimage.png", merged, compress_type=zipfile.ZIP_DEFLATED)
        archive.writestr("Thumbnails/thumbnail.png", thumbnail, compress_type=zipfile.ZIP_DEFLATED)
        archive.writestr(
            "data/reference.png",
            guide_png,
            compress_type=zipfile.ZIP_DEFLATED,
        )
        for index, item in enumerate(reversed(layers)):
            archive.write(
                paths.root / item["source_file"],
                f"data/layer{index:03d}.png",
                compress_type=zipfile.ZIP_DEFLATED,
            )
    _safe_write_new(ora_path, buffer.getvalue())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate provisional Richard puppet reconstruction layers.")
    parser.add_argument("--project-root", required=True, help="Absolute AI STORY STUDIO repository root.")
    parser.add_argument("--revision", help="Write into a new reconstruction/<revision>/ folder without overwriting.")
    args = parser.parse_args(argv)
    try:
        from .asset_workflow import resolve_project_paths

        generated = generate_reconstruction(
            resolve_project_paths(args.project_root),
            revision=args.revision,
        )
    except (OSError, WorkflowError) as exc:
        parser.error(str(exc))
        return 2
    print(f"Generated {len(generated)} provisional registered layers.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
