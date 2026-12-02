import hashlib
import json
import struct
import sys
import zlib
from pathlib import Path

import pytest


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
PLUGIN_ROOT = REPOSITORY_ROOT / "tools" / "krita_plugin"
sys.path.insert(0, str(PLUGIN_ROOT))

from ai_story_studio.asset_workflow import (  # noqa: E402
    WorkflowError,
    approve_asset,
    atomic_commit_file,
    import_offset,
    load_manifest,
    mark_exported,
    mark_imported,
    mark_validated,
    resolve_candidate_report_target,
    resolve_candidate_target,
    resolve_export_target,
    resolve_project_paths,
    resolve_working_asset,
    save_manifest,
    validate_png,
)
from ai_story_studio.candidate_export import (  # noqa: E402
    CandidateLayer,
    export_traced_candidates,
    resolve_candidate_asset,
)
from ai_story_studio.reference_extraction import (  # noqa: E402
    ReferenceRegion,
    Raster,
    decode_png,
    encode_rgba_png,
    extract_region,
)


def _chunk(kind: bytes, data: bytes) -> bytes:
    checksum = zlib.crc32(kind + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", checksum)


def _rgba_png(width: int = 2, height: int = 1, pixels=None) -> bytes:
    pixels = pixels or [(210, 30, 40, 255), (0, 0, 0, 0)]
    raw = b"".join(b"\x00" + bytes(pixel for rgba in pixels[row * width : (row + 1) * width] for pixel in rgba) for row in range(height))
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", header)
        + _chunk(b"IDAT", zlib.compress(raw))
        + _chunk(b"IEND", b"")
    )


def _project(tmp_path: Path):
    root = tmp_path / "project"
    episode = root / "episodes" / "ep01"
    source_layers = (
        episode / "characters" / "richard_hayes" / "puppet" / "source_layers"
    )
    source_layers.mkdir(parents=True)
    (episode / "episode.json").write_text("{}", encoding="utf-8")
    paths = resolve_project_paths(root)
    manifest = {
        "schema_version": 1,
        "character_id": "richard_hayes",
        "character_name": "Richard Hayes",
        "assets": [
            {
                "id": "head",
                "character_id": "richard_hayes",
                "component": "Head",
                "anatomical_side": None,
                "source_document": "episodes/ep01/characters/richard_hayes/reference/richard_hayes_reference_sheet_hires.png",
                "source_file": None,
                "exported_file": None,
                "width": None,
                "height": None,
                "image_format": None,
                "transparency": None,
                "status": "planned",
                "approval_status": "pending",
                "validation_status": "not_run",
                "krita_layer_name": "AI_STORY_STUDIO_ASSET:head | Head",
                "created_at": "2026-12-02T15:14:20+00:00",
                "updated_at": "2026-12-02T15:14:20+00:00",
                "approved_at": None,
                "exported_at": None,
                "validated_at": None,
            }
        ],
    }
    save_manifest(paths, manifest)
    return root, paths, manifest


def _add_manifest_asset(manifest, asset_id, role="production_component"):
    asset = {
        "id": asset_id,
        "character_id": "richard_hayes",
        "component": asset_id.replace("_", " ").title(),
        "anatomical_side": None,
        "source_document": None,
        "source_file": None,
        "exported_file": None,
        "width": None,
        "height": None,
        "image_format": None,
        "transparency": None,
        "status": "planned",
        "approval_status": "pending",
        "validation_status": "not_run",
        "asset_role": role,
    }
    manifest["assets"].append(asset)
    return asset


def _bgra_canvas(width, height, visible_pixels=()):
    pixels = bytearray(width * height * 4)
    for x, y, red, green, blue, alpha in visible_pixels:
        offset = (y * width + x) * 4
        pixels[offset : offset + 4] = bytes((blue, green, red, alpha))
    return bytes(pixels)


def test_project_path_resolution_uses_configured_project_root(tmp_path):
    root, paths, _ = _project(tmp_path)
    assert paths.root == root.resolve()
    assert paths.source_layers.is_relative_to(root.resolve())
    assert paths.manifest.is_relative_to(root.resolve())


def test_richard_manifest_starts_with_planned_unapproved_assets():
    paths = resolve_project_paths(REPOSITORY_ROOT)
    manifest = load_manifest(paths)
    assert manifest["assets"]
    assert len({asset["id"] for asset in manifest["assets"]}) == len(manifest["assets"])
    production_assets = [
        asset for asset in manifest["assets"]
        if asset.get("asset_role", "production_component") == "production_component"
    ]
    assert production_assets
    assert {asset["status"] for asset in production_assets} <= {"planned", "working"}
    assert {asset["approval_status"] for asset in production_assets} == {"pending"}
    assert {asset["validation_status"] for asset in production_assets} <= {"not_run", "passed"}
    reconstructed = [
        asset for asset in production_assets
        if asset.get("provenance_status") == "provisional_visible_source_segmentation"
    ]
    assert reconstructed
    assert {asset["status"] for asset in reconstructed} == {"working"}
    assert {asset["validation_status"] for asset in reconstructed} == {"passed"}
    assert {asset["production_readiness"] for asset in reconstructed} == {
        "provisional_reconstruction_not_approved"
    }
    source_reference_hash = hashlib.sha256(
        (paths.root / "episodes/ep01/characters/richard_hayes/reference/richard_hayes_reference_sheet_hires.png").read_bytes()
    ).hexdigest()
    for asset in reconstructed:
        image_path = paths.root / asset["source_file"]
        info = validate_png(image_path)
        assert (info.width, info.height) == (800, 1800)
        assert info.has_alpha and info.has_transparent_pixels and info.has_visible_pixels
        assert info.sha256 == asset["output_sha256"]
        assert asset["source_sha256"] == source_reference_hash
        assert asset["source_view_file"].endswith("reference_front_full_body.png")
    assert {"hair_back", "hair_front", "head", "right_hand_pen_grip", "left_hand_desk_brace"} <= {
        asset["id"] for asset in production_assets
    }

    reference_assets = [asset for asset in manifest["assets"] if asset.get("asset_role") == "reference_only"]
    assert len(reference_assets) == 9
    for asset in reference_assets:
        assert asset["status"] in {"working", "imported", "approved"}
        assert asset["approval_status"] in {"pending", "approved"}
        assert asset["production_readiness"] == "reference_only"
        assert asset["validation_status"] == "passed"
        image_path = paths.root / asset["source_file"]
        info = validate_png(image_path)
        assert (info.width, info.height) == (asset["width"], asset["height"])
        assert info.sha256 == asset["output_sha256"]


def test_project_root_must_be_absolute_and_contain_episode(tmp_path):
    with pytest.raises(WorkflowError, match="absolute"):
        resolve_project_paths("relative/path")
    with pytest.raises(WorkflowError, match="episode.json"):
        resolve_project_paths(tmp_path)


def test_registered_layer_import_preserves_reference_alignment_without_scaling():
    assert import_offset(800, 1800, 800, 1800) == (0, 0)
    assert import_offset(290, 840, 800, 1800) == (255, 450)
    assert import_offset(200, 300, 800, 1800, (290, 180)) == (290, 180)
    with pytest.raises(WorkflowError, match="registered"):
        import_offset(290, 840, 1080, 1920)
    with pytest.raises(WorkflowError, match="not scaled"):
        import_offset(300, 840, 800, 1800)


def test_reference_matte_retains_color_and_generates_transparent_rgba():
    width, height = 40, 40
    background = (245, 239, 223)
    pixels = bytearray(bytes((*background, 255)) * (width * height))
    for y in range(12, 29):
        for x in range(10, 31):
            index = (y * width + x) * 4
            pixels[index : index + 4] = bytes((83, 91, 102, 255))
    raster = Raster(width, height, bytes(pixels), 4)
    region = ReferenceRegion("synthetic", "Synthetic", "test", None, (2, 2, 38, 38), (100, 100))

    extracted = extract_region(raster, region, background)
    assert extracted.visible_bbox == (10, 12, 31, 29)
    assert extracted.source_bbox == (6, 8, 35, 33)
    assert (extracted.output_width, extracted.output_height) == (29, 25)
    assert extracted.confidence == "high"
    assert extracted.transparent_pixels > 0
    assert validate_png_from_bytes(extracted.png_bytes) == (29, 25)

    decoded_reference = (83, 91, 102)
    rgba = _decode_rgba_for_test(extracted.png_bytes)
    visible_index = ((12 - 8) * 29 + (10 - 6)) * 4
    assert tuple(rgba[visible_index : visible_index + 3]) == decoded_reference
    assert rgba[visible_index + 3] == 255
    assert rgba[3] == 0
    roundtrip = decode_png(encode_rgba_png(2, 1, bytes((1, 2, 3, 255, 4, 5, 6, 0))))
    assert (roundtrip.width, roundtrip.height, roundtrip.channels) == (2, 1, 4)
    assert roundtrip.pixels == bytes((1, 2, 3, 255, 4, 5, 6, 0))


def validate_png_from_bytes(payload: bytes) -> tuple[int, int]:
    import tempfile

    with tempfile.TemporaryDirectory() as temporary_directory:
        image = Path(temporary_directory) / "cutout.png"
        image.write_bytes(payload)
        info = validate_png(image)
        return info.width, info.height


def _decode_rgba_for_test(payload: bytes) -> bytes:
    width, height = struct.unpack_from(">II", payload, 16)
    offset = 8
    compressed = bytearray()
    while offset < len(payload):
        length = struct.unpack_from(">I", payload, offset)[0]
        kind = payload[offset + 4 : offset + 8]
        start = offset + 8
        if kind == b"IDAT":
            compressed.extend(payload[start : start + length])
        offset = start + length + 4
        if kind == b"IEND":
            break
    decoded = zlib.decompress(bytes(compressed))
    row_length = width * 4
    assert len(decoded) == height * (row_length + 1)
    return b"".join(
        decoded[row * (row_length + 1) + 1 : (row + 1) * (row_length + 1)]
        for row in range(height)
    )


def test_reference_only_asset_cannot_be_exported_even_after_approval(tmp_path):
    _, _, manifest = _project(tmp_path)
    asset = manifest["assets"][0]
    asset.update(
        asset_role="reference_only",
        approval_status="approved",
        status="approved",
    )
    with pytest.raises(WorkflowError, match="reference-only"):
        mark_exported(
            manifest,
            "head",
            "episodes/ep01/characters/richard_hayes/puppet/exports/head.png",
            validate_png_from_bytes_as_info(_rgba_png()),
        )


def validate_png_from_bytes_as_info(payload: bytes):
    import tempfile

    with tempfile.TemporaryDirectory() as temporary_directory:
        image = Path(temporary_directory) / "cutout.png"
        image.write_bytes(payload)
        return validate_png(image)


def test_working_asset_path_rejects_traversal_and_external_symlinks(tmp_path):
    _, paths, _ = _project(tmp_path)
    with pytest.raises(WorkflowError):
        resolve_working_asset(paths, "..\\outside.png")

    outside = tmp_path / "outside.png"
    outside.write_bytes(_rgba_png())
    link = paths.source_layers / "linked.png"
    try:
        link.symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("This Windows account cannot create symbolic links.")
    with pytest.raises(WorkflowError):
        resolve_working_asset(paths, link.name)


def test_manifest_import_approval_and_export_transitions(tmp_path):
    _, paths, manifest = _project(tmp_path)
    source = paths.source_layers / "head.png"
    source.write_bytes(_rgba_png())
    png = validate_png(resolve_working_asset(paths, "head.png"))

    record = mark_imported(
        manifest,
        "head",
        "episodes/ep01/characters/richard_hayes/puppet/source_layers/head.png",
        "episodes/ep01/characters/richard_hayes/puppet/tracing.kra",
        png,
    )
    assert record["status"] == "imported"
    assert record["approval_status"] == "pending"
    with pytest.raises(WorkflowError, match="explicitly approved"):
        mark_exported(manifest, "head", "episodes/ep01/characters/richard_hayes/puppet/exports/head.png", png)

    approve_asset(manifest, "head")
    assert record["status"] == "approved"
    target = resolve_export_target(paths, "head")
    exported = mark_exported(
        manifest,
        "head",
        target.relative_to(paths.root).as_posix(),
        png,
    )
    assert exported["status"] == "exported"
    assert exported["validation_status"] == "not_run"
    mark_validated(manifest, "head", png)
    assert exported["status"] == "validated"
    assert exported["approval_status"] == "approved"
    assert exported["validation_status"] == "passed"

    save_manifest(paths, manifest)
    loaded = load_manifest(paths)
    assert loaded["assets"][0]["exported_file"].endswith("/head.png")


def test_png_validation_checks_decode_alpha_and_visibility(tmp_path):
    image = tmp_path / "cutout.png"
    image.write_bytes(_rgba_png())
    info = validate_png(image)
    assert (info.width, info.height, info.format) == (2, 1, "PNG")
    assert info.has_alpha
    assert info.has_transparent_pixels
    assert info.has_visible_pixels

    opaque = tmp_path / "opaque.png"
    opaque.write_bytes(_rgba_png(pixels=[(255, 255, 255, 255), (255, 255, 255, 255)]))
    with pytest.raises(WorkflowError, match="transparent pixels"):
        validate_png(opaque)

    corrupted = tmp_path / "corrupted.png"
    content = bytearray(_rgba_png())
    content[29] ^= 0xFF
    corrupted.write_bytes(content)
    with pytest.raises(WorkflowError, match="checksum"):
        validate_png(corrupted)


def test_export_requires_explicit_overwrite_confirmation(tmp_path):
    _, paths, _ = _project(tmp_path)
    destination = resolve_export_target(paths, "head")
    destination.write_bytes(b"existing approved file")
    temp_file = destination.parent / ".head.tmp.png"
    temp_file.write_bytes(_rgba_png())

    with pytest.raises(FileExistsError, match="explicit confirmation"):
        atomic_commit_file(temp_file, destination)
    assert destination.read_bytes() == b"existing approved file"
    assert temp_file.exists()

    atomic_commit_file(temp_file, destination, overwrite=True)
    assert validate_png(destination).has_transparent_pixels
    assert not temp_file.exists()


def test_plugin_package_and_metadata_are_well_formed():
    import ast
    import configparser

    plugin_package = PLUGIN_ROOT / "ai_story_studio"
    metadata_file = PLUGIN_ROOT / "ai_story_studio.desktop"
    parser = configparser.ConfigParser(interpolation=None)
    parser.read(metadata_file, encoding="utf-8")
    metadata = parser["Desktop Entry"]
    assert metadata["ServiceTypes"] == "Krita/PythonPlugin"
    assert metadata["X-KDE-Library"] == "ai_story_studio"
    assert metadata["X-Python-2-Compatible"].lower() == "false"
    assert metadata["Name"] == "AI STORY STUDIO"

    for source in plugin_package.glob("*.py"):
        ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
    plugin_source = (plugin_package / "ai_story_studio.py").read_text(encoding="utf-8")
    extraction_source = (plugin_package / "reference_extraction.py").read_text(encoding="utf-8")
    assert "class AIStoryStudioDocker(DockWidget)" in plugin_source
    assert "addDockWidgetFactory" in plugin_source
    assert "selectedNodes()" in plugin_source
    assert "Import all extracted references" in plugin_source
    assert "Export traced candidates (non-production)" in plugin_source
    assert "export_traced_candidates(" in plugin_source
    assert "Import provisional reconstruction layers" in plugin_source
    assert "import_reconstruction_layers(" in plugin_source
    assert "REFERENCE ONLY" in plugin_source
    assert "approve_asset(" in plugin_source
    assert "atomic_commit_file(" in plugin_source
    assert 'asset.get("asset_role", "production_component") != "production_component"' in (
        (plugin_package / "asset_workflow.py").read_text(encoding="utf-8")
    )
    assert "def extract_reference_assets" in extraction_source


def test_traced_candidate_export_preserves_full_canvas_rgba_and_registration(tmp_path):
    _, paths, manifest = _project(tmp_path)
    asset = manifest["assets"][0]
    original_manifest = json.dumps(manifest, sort_keys=True)
    width, height = 8, 6
    layer = CandidateLayer(
        "AI_STORY_STUDIO_ASSET:head",
        "paintlayer",
        _bgra_canvas(
            width,
            height,
            (
                (6, 4, 12, 34, 56, 255),
                (7, 4, 70, 80, 90, 128),
            ),
        ),
    )

    result = export_traced_candidates(
        paths, manifest, [layer], width, height, "tracing.kra"
    )
    candidate = resolve_candidate_target(paths, "head")
    png = validate_png(candidate)
    rgba = _decode_rgba_for_test(candidate.read_bytes())

    assert result.exported_asset_ids == ("head",)
    assert (png.width, png.height) == (width, height)
    assert png.has_alpha and png.has_transparent_pixels
    assert tuple(rgba[(4 * width + 6) * 4 : (4 * width + 6) * 4 + 4]) == (
        12,
        34,
        56,
        255,
    )
    assert tuple(rgba[(4 * width + 7) * 4 : (4 * width + 7) * 4 + 4]) == (
        70,
        80,
        90,
        128,
    )
    assert asset["status"] == "planned"
    assert asset["approval_status"] == "pending"
    assert asset["validation_status"] == "not_run"
    assert json.dumps(manifest, sort_keys=True) == original_manifest

    report = result.report_path.read_text(encoding="utf-8")
    assert "AI_STORY_STUDIO_ASSET:head" in report
    assert "8 × 6 px" in report
    assert png.sha256 in report
    assert "non-production candidates only" in report
    assert result.report_path == resolve_candidate_report_target(paths)


def test_candidate_export_skips_empty_and_rejects_reference_only_layers(tmp_path):
    _, paths, manifest = _project(tmp_path)
    eye = _add_manifest_asset(manifest, "left_eye")
    reference = _add_manifest_asset(manifest, "reference_front_full_body", "reference_only")
    width, height = 4, 3
    layers = [
        CandidateLayer(
            "Left Eye — anatomical left",
            "paintlayer",
            _bgra_canvas(width, height),
        ),
        CandidateLayer(
            "AI_STORY_STUDIO_ASSET:reference_front_full_body",
            "paintlayer",
            _bgra_canvas(width, height, ((1, 1, 1, 2, 3, 255),)),
        ),
    ]

    result = export_traced_candidates(paths, manifest, layers, width, height, "tracing.kra")

    assert result.exported_asset_ids == ()
    assert any("empty" in reason for name, reason in result.skipped_layers if "Left Eye" in name)
    assert any(
        "reference-only" in reason
        for name, reason in result.skipped_layers
        if "reference_front_full_body" in name
    )
    assert eye["status"] == "planned" and eye["approval_status"] == "pending"
    assert reference["validation_status"] == "not_run"
    assert not list((paths.puppet_root / "candidates").glob("*.candidate.png"))
    assert "No non-empty eligible layers" in result.report_path.read_text(encoding="utf-8")

    with pytest.raises(WorkflowError, match="reference-only"):
        resolve_candidate_asset("AI_STORY_STUDIO_ASSET:reference_front_full_body", manifest)


def test_candidate_labels_must_be_exact_and_layer_names_are_conservative(tmp_path):
    _, _, manifest = _project(tmp_path)
    eye = _add_manifest_asset(manifest, "left_eye")
    with pytest.raises(WorkflowError, match="exactly"):
        resolve_candidate_asset("AI_STORY_STUDIO_ASSET:head | Head", manifest)
    with pytest.raises(WorkflowError, match="exactly"):
        resolve_candidate_asset("AI_STORY_STUDIO_ASSET:head/../outside", manifest)
    assert resolve_candidate_asset("Left Eye — anatomical left", manifest) is eye
    assert resolve_candidate_asset("Left Eye", manifest) is None


def test_candidate_workflow_maps_only_the_four_exact_eye_layer_names(tmp_path):
    _, _, manifest = _project(tmp_path)
    expected = {
        "Left Eye — anatomical left": "left_eye",
        "Right Eye — anatomical right": "right_eye",
        "Left Eyelids — anatomical left": "left_eyelid",
        "Right Eyelids — anatomical right": "right_eyelid",
    }
    assets = {
        asset_id: _add_manifest_asset(manifest, asset_id)
        for asset_id in expected.values()
    }

    for layer_name, asset_id in expected.items():
        assert resolve_candidate_asset(layer_name, manifest) is assets[asset_id]
    assert resolve_candidate_asset("Right Eyebrow — anatomical right", manifest) is None


def test_candidate_output_path_rejects_traversal_and_external_symlinks(tmp_path):
    _, paths, _ = _project(tmp_path)
    with pytest.raises(WorkflowError, match="identifier"):
        resolve_candidate_target(paths, "..\\outside")

    outside = tmp_path / "outside"
    outside.mkdir()
    candidate_root = paths.puppet_root / "candidates"
    try:
        candidate_root.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("This Windows account cannot create symbolic links.")
    with pytest.raises(WorkflowError, match="symbolic link"):
        resolve_candidate_target(paths, "head")


def test_candidate_export_refuses_existing_png_without_partial_batch_write(tmp_path):
    _, paths, manifest = _project(tmp_path)
    _add_manifest_asset(manifest, "left_eye")
    existing = resolve_candidate_target(paths, "head")
    existing.write_bytes(b"keep this candidate")
    original = existing.read_bytes()
    width, height = 2, 2
    layers = [
        CandidateLayer(
            "AI_STORY_STUDIO_ASSET:head",
            "paintlayer",
            _bgra_canvas(width, height, ((0, 0, 20, 30, 40, 255),)),
        ),
        CandidateLayer(
            "AI_STORY_STUDIO_ASSET:left_eye",
            "paintlayer",
            _bgra_canvas(width, height, ((1, 1, 50, 60, 70, 255),)),
        ),
    ]

    with pytest.raises(FileExistsError, match="not overwritten"):
        export_traced_candidates(paths, manifest, layers, width, height, "tracing.kra")

    assert existing.read_bytes() == original
    assert not resolve_candidate_target(paths, "left_eye").exists()
