import hashlib
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
PLUGIN_ROOT = REPOSITORY_ROOT / "tools" / "krita_plugin"
sys.path.insert(0, str(PLUGIN_ROOT))

from ai_story_studio.asset_workflow import (  # noqa: E402
    WorkflowError,
    load_manifest,
    resolve_reconstruction_asset,
    resolve_project_paths,
    save_manifest,
    validate_png,
)
from ai_story_studio.puppet_reconstruction import (  # noqa: E402
    CANVAS_OFFSET,
    CANVAS_SIZE,
    COMPONENTS,
    generate_reconstruction,
)
from ai_story_studio.reference_extraction import decode_png  # noqa: E402


def _project(tmp_path):
    root = tmp_path / "project"
    episode = root / "episodes" / "ep01"
    character = episode / "characters" / "richard_hayes"
    (character / "puppet" / "source_layers").mkdir(parents=True)
    (character / "reference").mkdir(parents=True)
    (episode / "episode.json").write_text("{}", encoding="utf-8")
    source = (
        REPOSITORY_ROOT
        / "episodes"
        / "ep01"
        / "characters"
        / "richard_hayes"
        / "puppet"
        / "source_layers"
        / "reference_front_full_body.png"
    )
    target_source = character / "puppet" / "source_layers" / source.name
    target_source.write_bytes(source.read_bytes())
    hires = (
        REPOSITORY_ROOT
        / "episodes"
        / "ep01"
        / "characters"
        / "richard_hayes"
        / "reference"
        / "richard_hayes_reference_sheet_hires.png"
    )
    (character / "reference" / hires.name).write_bytes(hires.read_bytes())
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
                "krita_layer_name": "AI_STORY_STUDIO_ASSET:head | Head",
                "created_at": "2026-12-02T00:00:00+00:00",
                "updated_at": "2026-12-02T00:00:00+00:00",
                "approved_at": None,
                "exported_at": None,
                "validated_at": None,
            }
        ],
    }
    save_manifest(paths, manifest)
    return paths, target_source, hires


def _visible_bounds(rgba, width, height):
    min_x, min_y = width, height
    max_x = max_y = -1
    for index in range(width * height):
        if rgba[index * 4 + 3]:
            x, y = index % width, index // width
            min_x, min_y = min(min_x, x), min(min_y, y)
            max_x, max_y = max(max_x, x), max(max_y, y)
    return min_x, min_y, max_x + 1, max_y + 1


@pytest.fixture(scope="module")
def generated_reconstruction(tmp_path_factory):
    paths, front_source, hires_source = _project(tmp_path_factory.mktemp("reconstruction"))
    source_hash = hashlib.sha256(hires_source.read_bytes()).hexdigest()
    front_hash = hashlib.sha256(front_source.read_bytes()).hexdigest()
    generated = generate_reconstruction(paths)
    return paths, generated, source_hash, front_hash, front_source, hires_source


def test_reconstruction_outputs_registered_transparent_layers_and_editable_svg(generated_reconstruction):
    paths, generated, source_hash, front_hash, front_source, hires_source = generated_reconstruction
    output = paths.puppet_root / "reconstruction"
    assert len(generated) == len(COMPONENTS)
    assert (output / "richard_hayes_puppet_reconstruction.svg").is_file()
    svg_root = ET.parse(output / "richard_hayes_puppet_reconstruction.svg").getroot()
    assert svg_root.attrib["width"] == str(CANVAS_SIZE[0])
    assert svg_root.attrib["height"] == str(CANVAS_SIZE[1])
    assert len([node for node in svg_root if node.tag.endswith("}g")]) == len(COMPONENTS)
    assert len([node for node in svg_root.iter() if node.tag.endswith("}clipPath")]) == len(COMPONENTS)

    for spec in COMPONENTS:
        image_path = output / f"{spec.asset_id}.png"
        info = validate_png(image_path)
        assert (info.width, info.height) == CANVAS_SIZE
        assert info.has_alpha and info.has_transparent_pixels and info.has_visible_pixels
        assert info.sha256 == next(item["sha256"] for item in generated if item["asset_id"] == spec.asset_id)

    shoe_raster = decode_png((output / "right_shoe.png").read_bytes())
    shoe_bounds = _visible_bounds(shoe_raster.pixels, shoe_raster.width, shoe_raster.height)
    assert shoe_bounds[0] >= CANVAS_OFFSET[0] + 36
    assert shoe_bounds[1] >= CANVAS_OFFSET[1] + 738
    assert shoe_bounds[2] <= CANVAS_OFFSET[0] + 119
    assert shoe_bounds[3] <= CANVAS_OFFSET[1] + 801
    front_raster = decode_png(front_source.read_bytes())
    visible_index = next(
        index
        for index in range(shoe_raster.width * shoe_raster.height)
        if shoe_raster.pixels[index * 4 + 3]
    )
    canvas_x, canvas_y = visible_index % shoe_raster.width, visible_index // shoe_raster.width
    local_x, local_y = canvas_x - CANVAS_OFFSET[0], canvas_y - CANVAS_OFFSET[1]
    source_index = (local_y * front_raster.width + local_x) * front_raster.channels
    output_index = visible_index * 4
    assert shoe_raster.pixels[output_index : output_index + 4] == front_raster.pixels[
        source_index : source_index + 4
    ]

    manifest = load_manifest(paths)
    records = {asset["id"]: asset for asset in manifest["assets"]}
    assert "left_leg" in records and "right_leg" in records
    for spec in COMPONENTS:
        asset = records[spec.asset_id]
        assert asset["status"] == "working"
        assert asset["approval_status"] == "pending"
        assert asset["validation_status"] == "passed"
        assert asset["production_readiness"] == "provisional_reconstruction_not_approved"
        assert asset["width"] == CANVAS_SIZE[0] and asset["height"] == CANVAS_SIZE[1]
        assert asset["output_sha256"] == validate_png(
            paths.root / asset["source_file"]
        ).sha256
        assert asset["source_sha256"] == source_hash
        assert asset["source_crop_origin_px"] == [33, 43]
        assert asset["canvas_registration_offset_px"] == list(CANVAS_OFFSET)
        assert asset["canvas_mask_bounds_px"][0] >= CANVAS_OFFSET[0]
        assert asset["canvas_mask_bounds_px"][1] >= CANVAS_OFFSET[1]

    assert hashlib.sha256(hires_source.read_bytes()).hexdigest() == source_hash
    assert hashlib.sha256(front_source.read_bytes()).hexdigest() == front_hash


def test_reconstruction_layer_path_is_confined_to_reported_revision(generated_reconstruction):
    paths, _, _, _, _, _ = generated_reconstruction
    manifest = load_manifest(paths)
    head = next(asset for asset in manifest["assets"] if asset["id"] == "head")
    assert resolve_reconstruction_asset(paths, "head", head["source_file"]).is_file()
    with pytest.raises(WorkflowError, match="safe project-relative"):
        resolve_reconstruction_asset(paths, "head", "episodes/ep01/characters/richard_hayes/puppet/reconstruction/../outside.png")


def test_krita_plugin_imports_layers_without_saving_active_document():
    plugin_source = (
        PLUGIN_ROOT / "ai_story_studio" / "ai_story_studio.py"
    ).read_text(encoding="utf-8")
    method_start = plugin_source.index("    def import_reconstruction_layers(")
    method_end = plugin_source.index("    def _selected_nodes(", method_start)
    importer = plugin_source[method_start:method_end]
    assert "PROVISIONAL RECONSTRUCTION — NOT APPROVED" in importer
    assert "resolve_reconstruction_asset(" in importer
    assert "addChildNode(" in importer
    assert "save_manifest(" in importer
    assert "document.save(" not in importer


def test_reconstruction_openraster_contains_layers_without_replacing_source_kra(generated_reconstruction):
    paths, _, _, _, _, _ = generated_reconstruction
    original_kra = (
        REPOSITORY_ROOT
        / "episodes"
        / "ep01"
        / "characters"
        / "richard_hayes"
        / "puppet"
        / "krita_workspace"
        / "richard_hayes_scene1_tracing.kra"
    )
    kra_hash = hashlib.sha256(original_kra.read_bytes()).hexdigest()

    ora_path = paths.puppet_root / "reconstruction" / "richard_hayes_reconstruction.ora"
    with zipfile.ZipFile(ora_path) as archive:
        assert archive.namelist()[0] == "mimetype"
        assert archive.read("mimetype") == b"image/openraster"
        assert "stack.xml" in archive.namelist()
        assert "mergedimage.png" in archive.namelist()
        stack = ET.fromstring(archive.read("stack.xml"))
        layers = [node for node in stack.iter("layer")]
        assert len(layers) == len(COMPONENTS) + 1
        assert any("REFERENCE ONLY" in layer.attrib["name"] for layer in layers)
        for layer in layers:
            data = archive.read(layer.attrib["src"])
            assert data.startswith(b"\x89PNG\r\n\x1a\n")

    assert hashlib.sha256(original_kra.read_bytes()).hexdigest() == kra_hash


def test_reconstruction_refuses_to_overwrite_an_existing_output(tmp_path):
    paths, _, _ = _project(tmp_path)
    output = paths.puppet_root / "reconstruction"
    output.mkdir()
    existing = output / "head.png"
    existing.write_bytes(b"keep existing")
    original = existing.read_bytes()

    with pytest.raises(FileExistsError, match="no files were replaced"):
        generate_reconstruction(paths)

    assert existing.read_bytes() == original
