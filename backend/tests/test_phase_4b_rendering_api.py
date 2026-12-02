from pathlib import Path
import math
import shutil
import struct
from subprocess import CompletedProcess
import subprocess
import zlib

import pytest
from fastapi.testclient import TestClient

from app.api import rendering as rendering_api
from app.main import app
from app.services import render_service


client = TestClient(app)


def create_scene(project_name: str, chapter_title: str, scene_title: str, duration: int = 2):
    project = client.post("/api/projects", json={"name": project_name}).json()
    chapter = client.post(
        f"/api/projects/{project['id']}/chapters", json={"title": chapter_title}
    ).json()
    scene = client.post(
        f"/api/projects/{project['id']}/chapters/{chapter['id']}/scenes",
        json={"title": scene_title, "estimated_duration_seconds": duration},
    ).json()
    return project["id"], chapter["id"], scene["id"]


def render_url(project_id: int, chapter_id: int) -> str:
    return f"/api/projects/{project_id}/chapters/{chapter_id}/render"


def sprite_png_header(width: int = 24, height: int = 32) -> bytes:
    return (
        b"\x89PNG\r\n\x1a\n"
        + (13).to_bytes(4, "big")
        + b"IHDR"
        + width.to_bytes(4, "big")
        + height.to_bytes(4, "big")
        + bytes([8, 6, 0, 0, 0])
        + b"\x00\x00\x00\x00"
    )


def write_rgba_png(path: Path, width: int, height: int, pixel) -> None:
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        for x in range(width):
            raw.extend(pixel(x, y))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (
            len(data).to_bytes(4, "big")
            + kind
            + data
            + (zlib.crc32(kind + data) & 0xFFFFFFFF).to_bytes(4, "big")
        )

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(bytes(raw)))
        + chunk(b"IEND", b"")
    )
    path.write_bytes(png)


def fake_ffmpeg(
    monkeypatch,
    workspace: Path,
    *,
    fail_at: int | None = None,
    failure_message: str = "mock FFmpeg failure",
):
    calls = []
    monkeypatch.setattr(render_service, "WORKSPACE_DIR", workspace)
    monkeypatch.setattr(render_service.shutil, "which", lambda _name: "ffmpeg")

    def run(args, **kwargs):
        calls.append(args)
        output = Path(args[-1])
        if fail_at == len(calls):
            return CompletedProcess(args, 1, "", failure_message)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(b"mock-video")
        return CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(render_service.subprocess, "run", run)
    return calls


def test_chapter_render_success_uses_scene_position_and_cleans_intermediates(tmp_path, monkeypatch):
    project_id, chapter_id, first_id = create_scene("Render project", "Episode", "First")
    # Create a second scene in the same chapter, then reorder to prove DB position is respected.
    second_scene = client.post(
        f"/api/projects/{project_id}/chapters/{chapter_id}/scenes",
        json={"title": "Second", "estimated_duration_seconds": 3},
    ).json()
    second_id = second_scene["id"]
    client.patch(
        f"/api/projects/{project_id}/chapters/{chapter_id}/scenes/order",
        json={"ordered_ids": [second_id, first_id]},
    )
    images = tmp_path / "assets" / "images"
    images.mkdir(parents=True)
    (images / "first.png").write_bytes(b"\x89PNG\r\n\x1a\nmock-image")
    (images / "second.jpg").write_bytes(b"\xff\xd8\xffmock-image")
    calls = fake_ffmpeg(monkeypatch, tmp_path)

    response = client.post(
        render_url(project_id, chapter_id),
        json={"scenes": [
            {"scene_id": first_id, "image_filename": "first.png"},
            {"scene_id": second_id, "image_filename": "second.jpg", "duration_seconds": 4},
        ]},
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["project_id"] == project_id
    assert body["chapter_id"] == chapter_id
    assert body["scene_count"] == 2
    output_path = tmp_path / body["relative_path"]
    assert output_path.is_file()
    first_render_input = Path(calls[0][calls[0].index("-i") + 1]).resolve()
    second_render_input = Path(calls[1][calls[1].index("-i") + 1]).resolve()
    assert first_render_input == (images / "second.jpg").resolve()
    assert second_render_input == (images / "first.png").resolve()
    assert first_render_input.is_relative_to(images.resolve())
    assert second_render_input.is_relative_to(images.resolve())
    assert not list((tmp_path / "temp").iterdir())


def test_render_rejects_foreign_scene_and_foreign_chapter(tmp_path, monkeypatch):
    project_id, chapter_id, _ = create_scene("Owner project", "Episode", "Owned")
    foreign_project_id, foreign_chapter_id, foreign_scene_id = create_scene(
        "Foreign project", "Episode", "Foreign"
    )
    fake_ffmpeg(monkeypatch, tmp_path)
    response = client.post(
        render_url(project_id, chapter_id),
        json={"scenes": [{"scene_id": foreign_scene_id, "image_filename": "x.png"}]},
    )
    assert response.status_code == 422
    response = client.post(
        render_url(project_id, foreign_chapter_id),
        json={"scenes": [{"scene_id": foreign_scene_id, "image_filename": "x.png"}]},
    )
    assert response.status_code == 404


@pytest.mark.parametrize("filename", ["../secret.png", "C:\\secret.png", "/tmp/secret.png", "folder\\image.png"])
def test_render_rejects_unsafe_filenames(tmp_path, monkeypatch, filename):
    project_id, chapter_id, scene_id = create_scene("Unsafe render", "Episode", "Scene")
    fake_ffmpeg(monkeypatch, tmp_path)
    response = client.post(
        render_url(project_id, chapter_id),
        json={"scenes": [{"scene_id": scene_id, "image_filename": filename}]},
    )
    assert response.status_code == 422


def test_render_rejects_unsupported_and_missing_images(tmp_path, monkeypatch):
    project_id, chapter_id, scene_id = create_scene("Missing image", "Episode", "Scene")
    fake_ffmpeg(monkeypatch, tmp_path)
    url = render_url(project_id, chapter_id)
    assert client.post(url, json={"scenes": [{"scene_id": scene_id, "image_filename": "photo.gif"}]}).status_code == 422
    assert client.post(url, json={"scenes": [{"scene_id": scene_id, "image_filename": "absent.png"}]}).status_code == 404


def test_render_reports_missing_ffmpeg(tmp_path, monkeypatch):
    project_id, chapter_id, scene_id = create_scene("No ffmpeg", "Episode", "Scene")
    monkeypatch.setattr(render_service, "WORKSPACE_DIR", tmp_path)
    monkeypatch.setattr(render_service.shutil, "which", lambda _name: None)
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    response = client.post(
        render_url(project_id, chapter_id),
        json={"scenes": [{"scene_id": scene_id, "image_filename": "any.png"}]},
    )
    assert response.status_code == 503


def test_render_uses_localappdata_ffmpeg_fallback(tmp_path, monkeypatch):
    project_id, chapter_id, scene_id = create_scene("FFmpeg fallback", "Episode", "Scene")
    workspace = tmp_path / "workspace"
    images = workspace / "assets" / "images"
    images.mkdir(parents=True)
    (images / "frame.png").write_bytes(b"\x89PNG\r\n\x1a\nmock-image")

    local_app_data = tmp_path / "local-app-data"
    fallback_executable = local_app_data / render_service.WINDOWS_FFMPEG_RELATIVE_PATH
    fallback_executable.parent.mkdir(parents=True)
    fallback_executable.write_bytes(b"mock executable")

    calls = fake_ffmpeg(monkeypatch, workspace)
    monkeypatch.setattr(render_service.shutil, "which", lambda _name: None)
    monkeypatch.setenv("LOCALAPPDATA", str(local_app_data))

    response = client.post(
        render_url(project_id, chapter_id),
        json={"scenes": [{"scene_id": scene_id, "image_filename": "frame.png"}]},
    )

    assert response.status_code == 201, response.text
    assert calls
    assert all(args[0] == str(fallback_executable.resolve()) for args in calls)


def test_render_reports_ffmpeg_failure_and_cleans_files(tmp_path, monkeypatch):
    project_id, chapter_id, scene_id = create_scene("FFmpeg failure", "Episode", "Scene")
    images = tmp_path / "assets" / "images"
    images.mkdir(parents=True)
    (images / "frame.png").write_bytes(b"\x89PNG\r\n\x1a\nmock-image")
    fake_ffmpeg(monkeypatch, tmp_path, fail_at=1)
    response = client.post(
        render_url(project_id, chapter_id),
        json={"scenes": [{"scene_id": scene_id, "image_filename": "frame.png"}]},
    )
    assert response.status_code == 502
    assert not list((tmp_path / "temp").iterdir())
    assert not list((tmp_path / "renders").glob("*.mp4"))


def test_render_reports_invalid_image_data(tmp_path, monkeypatch):
    project_id, chapter_id, scene_id = create_scene("Invalid image", "Episode", "Scene")
    images = tmp_path / "assets" / "images"
    images.mkdir(parents=True)
    (images / "broken.png").write_bytes(b"not a real image")
    fake_ffmpeg(monkeypatch, tmp_path)
    response = client.post(
        render_url(project_id, chapter_id),
        json={"scenes": [{"scene_id": scene_id, "image_filename": "broken.png"}]},
    )
    assert response.status_code == 422
    assert "invalid" in response.json()["detail"].lower()


def test_rendered_video_route_serves_only_generated_mp4_files(tmp_path, monkeypatch):
    monkeypatch.setattr(rendering_api, "WORKSPACE_DIR", tmp_path)
    renders = tmp_path / "renders"
    renders.mkdir()
    filename = "chapter_2_0123456789abcdef0123456789abcdef.mp4"
    (renders / filename).write_bytes(b"mock-video")

    response = client.get(f"/api/renders/{filename}")

    assert response.status_code == 200
    assert response.headers["content-type"] == "video/mp4"
    assert response.headers["content-disposition"].startswith("inline;")
    assert response.content == b"mock-video"
    assert client.get("/api/renders/not-a-render.mp4").status_code == 404


def test_character_animation_builds_keyframed_ffmpeg_composition(tmp_path, monkeypatch):
    project_id, chapter_id, scene_id = create_scene("Animation render", "Episode", "Entrance", 4)
    images = tmp_path / "assets" / "images"
    images.mkdir(parents=True)
    (images / "background.png").write_bytes(b"\x89PNG\r\n\x1a\nbackground")
    (images / "hero.png").write_bytes(sprite_png_header())
    calls = fake_ffmpeg(monkeypatch, tmp_path)
    keyframes = [
        {"time_seconds": 0, "x": -80, "y": 540, "scale": 0.5, "rotation_degrees": -5, "opacity": 0},
        {"time_seconds": 1, "x": 160, "y": 520, "scale": 0.7, "rotation_degrees": 0, "opacity": 1},
        {"time_seconds": 3, "x": 880, "y": 520, "scale": 0.9, "rotation_degrees": 5, "opacity": 1},
        {"time_seconds": 4, "x": 880, "y": 520, "scale": 0.9, "rotation_degrees": 5, "opacity": 1},
    ]

    response = client.post(
        render_url(project_id, chapter_id),
        json={"scenes": [{
            "scene_id": scene_id,
            "image_filename": "background.png",
            "duration_seconds": 4,
            "character_animation": {"sprite_filename": "hero.png", "keyframes": keyframes},
        }]},
    )

    assert response.status_code == 201, response.text
    assert response.json()["scene_count"] == 1
    animated_call = calls[0]
    assert "-filter_complex" in animated_call
    first_input = animated_call.index("-i")
    second_input = animated_call.index("-i", first_input + 1)
    assert animated_call[first_input + 1].endswith("background.png")
    assert animated_call[second_input + 1].endswith("hero.png")
    graph = animated_call[animated_call.index("-filter_complex") + 1]
    assert "geq=" in graph
    assert "overlay=" in graph
    assert "-frames:v" in animated_call
    assert animated_call[animated_call.index("-frames:v") + 1] == "96"


@pytest.mark.parametrize("loop", [True, False])
def test_sprite_sheet_configuration_builds_frame_selection_and_movement(tmp_path, monkeypatch, loop):
    project_id, chapter_id, scene_id = create_scene("Sprite sheet", "Episode", "Walk", 2)
    images = tmp_path / "assets" / "images"
    images.mkdir(parents=True)
    (images / "background.png").write_bytes(b"\x89PNG\r\n\x1a\nbackground")
    (images / "walk.png").write_bytes(sprite_png_header(96, 64))
    calls = fake_ffmpeg(monkeypatch, tmp_path)
    keyframes = [
        {"time_seconds": 0, "x": 100, "y": 520, "scale": 1, "rotation_degrees": 0, "opacity": 1},
        {"time_seconds": 2, "x": 900, "y": 520, "scale": 1, "rotation_degrees": 0, "opacity": 1},
    ]

    response = client.post(render_url(project_id, chapter_id), json={"scenes": [{
        "scene_id": scene_id,
        "image_filename": "background.png",
        "duration_seconds": 2,
        "character_animation": {
            "sprite_filename": "walk.png",
            "keyframes": keyframes,
            "sprite_sheet": {
                "frame_width": 24, "frame_height": 32, "columns": 4,
                "rows": 2, "state_row": 1,
            },
            "animation_state": "walk",
            "animation_fps": 12,
            "playback_speed": 1.5,
            "loop": loop,
            "facing": "left",
        },
    }]})

    assert response.status_code == 201, response.text
    graph = calls[0][calls[0].index("-filter_complex") + 1]
    frame_expression = "mod(floor(n*12*1.5/24),4)" if loop else "min(floor(n*12*1.5/24),3)"
    assert f"crop=w=24:h=32:x='{frame_expression}*24':y=32:exact=1" in graph
    assert "hflip" in graph
    assert "geq=" in graph and "overlay=" in graph


@pytest.mark.parametrize("config", [
    {"frame_width": 0, "frame_height": 32, "columns": 4, "rows": 1},
    {"frame_width": 32, "frame_height": 32, "columns": 4, "rows": 1, "state_row": 1},
])
def test_sprite_sheet_rejects_invalid_frame_configuration(tmp_path, monkeypatch, config):
    project_id, chapter_id, scene_id = create_scene("Invalid sheet", "Episode", "Walk")
    fake_ffmpeg(monkeypatch, tmp_path)
    response = client.post(render_url(project_id, chapter_id), json={"scenes": [{
        "scene_id": scene_id,
        "image_filename": "background.png",
        "character_animation": {
            "sprite_filename": "walk.png",
            "keyframes": [
                {"time_seconds": 0, "x": 10, "y": 10, "scale": 1, "rotation_degrees": 0, "opacity": 1},
                {"time_seconds": 5, "x": 10, "y": 10, "scale": 1, "rotation_degrees": 0, "opacity": 1},
            ],
            "sprite_sheet": config,
        },
    }]})
    assert response.status_code == 422


def test_sprite_sheet_dimensions_must_match_configured_grid(tmp_path, monkeypatch):
    project_id, chapter_id, scene_id = create_scene("Mismatched sheet", "Episode", "Walk")
    images = tmp_path / "assets" / "images"
    images.mkdir(parents=True)
    (images / "background.png").write_bytes(b"\x89PNG\r\n\x1a\nbackground")
    (images / "walk.png").write_bytes(sprite_png_header(95, 64))
    fake_ffmpeg(monkeypatch, tmp_path)
    response = client.post(render_url(project_id, chapter_id), json={"scenes": [{
        "scene_id": scene_id,
        "image_filename": "background.png",
        "character_animation": {
            "sprite_filename": "walk.png",
            "keyframes": [
                {"time_seconds": 0, "x": 10, "y": 10, "scale": 1, "rotation_degrees": 0, "opacity": 1},
                {"time_seconds": 5, "x": 10, "y": 10, "scale": 1, "rotation_degrees": 0, "opacity": 1},
            ],
            "sprite_sheet": {"frame_width": 24, "frame_height": 32, "columns": 4, "rows": 2},
        },
    }]})
    assert response.status_code == 422
    assert "dimensions" in response.json()["detail"]


def create_screenplay_entry(project_id: int, chapter_id: int, scene_id: int, entry_type: str = "dialogue"):
    response = client.post(
        f"/api/projects/{project_id}/chapters/{chapter_id}/scenes/{scene_id}/screenplay",
        json={"entry_type": entry_type, "content": "Telugu మాట!\nHindi संवाद।", "language_code": "te-hi-en"},
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_facial_timeline_and_dialogue_mouth_sequence_build_composition(tmp_path, monkeypatch):
    project_id, chapter_id, scene_id = create_scene("Facial timing", "Episode", "Dialogue", 2)
    entry = create_screenplay_entry(project_id, chapter_id, scene_id)
    images = tmp_path / "assets" / "images"
    images.mkdir(parents=True)
    (images / "background.png").write_bytes(b"\x89PNG\r\n\x1a\nbackground")
    write_rgba_png(images / "hero.png", 24, 32, lambda _x, _y: (240, 30, 20, 255))
    overlay_filenames = ["happy.png", "sad.png", "closed.png", "open.png"]
    for filename in overlay_filenames:
        write_rgba_png(images / filename, 24, 32, lambda _x, _y: (0, 0, 0, 0))
    calls = fake_ffmpeg(monkeypatch, tmp_path)

    response = client.post(render_url(project_id, chapter_id), json={"scenes": [{
        "scene_id": scene_id,
        "image_filename": "background.png",
        "duration_seconds": 2,
        "character_animation": {
            "sprite_filename": "hero.png",
            "keyframes": [
                {"time_seconds": 0, "x": 500, "y": 520, "scale": 1, "rotation_degrees": 0, "opacity": 1},
                {"time_seconds": 2, "x": 700, "y": 520, "scale": 1, "rotation_degrees": 0, "opacity": 1},
            ],
            "facial_animation": {
                "expression_overlays": {"happy": "happy.png", "sad": "sad.png"},
                "expression_keyframes": [
                    {"time_seconds": 0, "expression": "happy"},
                    {"time_seconds": 1, "expression": "sad"},
                ],
                "mouth_overlays": {"closed": "closed.png", "open": "open.png"},
                "dialogue_timings": [{
                    "screenplay_entry_id": entry["id"], "start_time_seconds": 0.2, "duration_seconds": 1,
                }],
                "mouth_sequence": ["open", "closed"],
                "mouth_state_duration_seconds": 0.2,
            },
        },
    }]})

    assert response.status_code == 201, response.text
    call = calls[0]
    assert call.count("-i") == 6
    for filename in overlay_filenames:
        input_index = call.index(str((images / filename).resolve()))
        assert Path(call[input_index]).is_relative_to(images.resolve())
    graph = call[call.index("-filter_complex") + 1]
    assert "between(t,0,1)" in graph
    assert "between(t,1,2)" in graph
    assert "between(t,0.2,0.4)+between(t,0.6,0.8)+between(t,1,1.2)" in graph
    assert "overlay=x=0:y=0" in graph


def test_facial_animation_rejects_foreign_screenplay_entry_and_wrong_overlay_dimensions(tmp_path, monkeypatch):
    project_id, chapter_id, scene_id = create_scene("Facial ownership", "Episode", "Scene", 5)
    foreign_project, foreign_chapter, foreign_scene = create_scene("Other facial project", "Episode", "Scene")
    foreign_entry = create_screenplay_entry(foreign_project, foreign_chapter, foreign_scene)
    images = tmp_path / "assets" / "images"
    images.mkdir(parents=True)
    (images / "background.png").write_bytes(b"\x89PNG\r\n\x1a\nbackground")
    write_rgba_png(images / "hero.png", 24, 32, lambda _x, _y: (240, 30, 20, 255))
    write_rgba_png(images / "happy.png", 24, 32, lambda _x, _y: (0, 0, 0, 0))
    fake_ffmpeg(monkeypatch, tmp_path)
    keyframes = [
        {"time_seconds": 0, "x": 10, "y": 10, "scale": 1, "rotation_degrees": 0, "opacity": 1},
        {"time_seconds": 5, "x": 20, "y": 10, "scale": 1, "rotation_degrees": 0, "opacity": 1},
    ]
    base = {
        "sprite_filename": "hero.png",
        "keyframes": keyframes,
        "facial_animation": {
            "expression_overlays": {"happy": "happy.png"},
            "expression_keyframes": [{"time_seconds": 0, "expression": "happy"}],
            "dialogue_timings": [{
                "screenplay_entry_id": foreign_entry["id"], "start_time_seconds": 0, "duration_seconds": 1,
            }],
            "mouth_overlays": {"slightly_open": "happy.png"},
            "mouth_sequence": ["slightly_open"],
        },
    }
    response = client.post(render_url(project_id, chapter_id), json={"scenes": [{
        "scene_id": scene_id, "image_filename": "background.png", "character_animation": base,
    }]})
    assert response.status_code == 422
    assert "this scene" in response.json()["detail"]

    write_rgba_png(images / "happy.png", 23, 32, lambda _x, _y: (0, 0, 0, 0))
    base["facial_animation"]["dialogue_timings"] = []
    response = client.post(render_url(project_id, chapter_id), json={"scenes": [{
        "scene_id": scene_id, "image_filename": "background.png", "character_animation": base,
    }]})
    assert response.status_code == 422
    assert "dimensions" in response.json()["detail"]


def test_dialogue_timing_rejects_non_dialogue_entries_and_scene_overrun(tmp_path, monkeypatch):
    project_id, chapter_id, scene_id = create_scene("Dialogue validation", "Episode", "Scene", 2)
    action_entry = create_screenplay_entry(project_id, chapter_id, scene_id, "action")
    images = tmp_path / "assets" / "images"
    images.mkdir(parents=True)
    (images / "background.png").write_bytes(b"\x89PNG\r\n\x1a\nbackground")
    write_rgba_png(images / "hero.png", 24, 32, lambda _x, _y: (240, 30, 20, 255))
    write_rgba_png(images / "mouth.png", 24, 32, lambda _x, _y: (0, 0, 0, 0))
    fake_ffmpeg(monkeypatch, tmp_path)
    payload = {
        "sprite_filename": "hero.png",
        "keyframes": [
            {"time_seconds": 0, "x": 10, "y": 10, "scale": 1, "rotation_degrees": 0, "opacity": 1},
            {"time_seconds": 2, "x": 10, "y": 10, "scale": 1, "rotation_degrees": 0, "opacity": 1},
        ],
        "facial_animation": {
            "mouth_overlays": {"open": "mouth.png"},
            "mouth_sequence": ["open"],
            "dialogue_timings": [{
                "screenplay_entry_id": action_entry["id"], "start_time_seconds": 0, "duration_seconds": 1,
            }],
        },
    }
    url = render_url(project_id, chapter_id)
    response = client.post(url, json={"scenes": [{
        "scene_id": scene_id, "image_filename": "background.png", "character_animation": payload,
    }]})
    assert response.status_code == 422
    assert "dialogue or narration" in response.json()["detail"]

    payload["facial_animation"]["dialogue_timings"] = [{
        "screenplay_entry_id": action_entry["id"], "start_time_seconds": 1.5, "duration_seconds": 1,
    }]
    dialogue_entry = create_screenplay_entry(project_id, chapter_id, scene_id)
    payload["facial_animation"]["dialogue_timings"][0]["screenplay_entry_id"] = dialogue_entry["id"]
    response = client.post(url, json={"scenes": [{
        "scene_id": scene_id, "image_filename": "background.png", "character_animation": payload,
    }]})
    assert response.status_code == 422
    assert "beyond the scene" in response.json()["detail"]


@pytest.mark.parametrize("playback_settings", [
    {"animation_fps": 0},
    {"animation_fps": 61},
    {"playback_speed": 0},
    {"playback_speed": 5},
    {"animation_state": "jump"},
    {"facing": "up"},
])
def test_sprite_sheet_rejects_invalid_playback_settings(tmp_path, monkeypatch, playback_settings):
    project_id, chapter_id, scene_id = create_scene("Invalid playback", "Episode", "Walk")
    fake_ffmpeg(monkeypatch, tmp_path)
    response = client.post(render_url(project_id, chapter_id), json={"scenes": [{
        "scene_id": scene_id,
        "image_filename": "background.png",
        "character_animation": {
            "sprite_filename": "walk.png",
            "keyframes": [
                {"time_seconds": 0, "x": 10, "y": 10, "scale": 1, "rotation_degrees": 0, "opacity": 1},
                {"time_seconds": 5, "x": 10, "y": 10, "scale": 1, "rotation_degrees": 0, "opacity": 1},
            ],
            "sprite_sheet": {"frame_width": 32, "frame_height": 32, "columns": 4, "rows": 1},
            **playback_settings,
        },
    }]})
    assert response.status_code == 422


def test_character_animation_rejects_missing_alpha_png_and_out_of_duration_keyframes(tmp_path, monkeypatch):
    project_id, chapter_id, scene_id = create_scene("Animation validation", "Episode", "Entrance", 2)
    images = tmp_path / "assets" / "images"
    images.mkdir(parents=True)
    (images / "background.png").write_bytes(b"\x89PNG\r\n\x1a\nbackground")
    (images / "opaque.png").write_bytes(sprite_png_header()[:25] + bytes([2]) + b"\x00\x00\x00\x00")
    fake_ffmpeg(monkeypatch, tmp_path)
    url = render_url(project_id, chapter_id)
    animation = {
        "sprite_filename": "opaque.png",
        "keyframes": [
            {"time_seconds": 0, "x": 10, "y": 10, "scale": 1, "rotation_degrees": 0, "opacity": 1},
            {"time_seconds": 2, "x": 20, "y": 10, "scale": 1, "rotation_degrees": 0, "opacity": 1},
        ],
    }
    payload = {"scenes": [{"scene_id": scene_id, "image_filename": "background.png", "duration_seconds": 2, "character_animation": animation}]}
    assert client.post(url, json=payload).status_code == 422

    (images / "hero.png").write_bytes(sprite_png_header())
    payload["scenes"][0]["character_animation"] = {
        **animation,
        "sprite_filename": "hero.png",
        "keyframes": [animation["keyframes"][0], {
            **animation["keyframes"][1], "time_seconds": 3,
        }],
    }
    response = client.post(url, json=payload)
    assert response.status_code == 422
    assert "beyond scene" in response.json()["detail"]


def test_real_ffmpeg_animation_has_expected_duration_and_moves_sprite(tmp_path, monkeypatch):
    ffmpeg = render_service.find_ffmpeg()
    if not ffmpeg:
        pytest.skip("FFmpeg is not available for the local media integration test.")
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        possible_probe = Path(ffmpeg).with_name("ffprobe.exe" if Path(ffmpeg).suffix.lower() == ".exe" else "ffprobe")
        if possible_probe.is_file():
            ffprobe = str(possible_probe)
    if not ffprobe:
        pytest.skip("FFprobe is not available to verify rendered media metadata.")

    project_id, chapter_id, scene_id = create_scene("Real animation render", "Episode", "Entrance", 3)
    workspace = tmp_path / "animation-workspace"
    images = workspace / "assets" / "images"
    images.mkdir(parents=True)
    write_rgba_png(images / "background.png", 32, 24, lambda _x, _y: (15, 40, 180, 255))
    write_rgba_png(
        images / "sprite.png",
        32,
        40,
        lambda x, y: (240, 30, 20, 255) if math.hypot(x - 16, y - 20) <= 13 else (0, 0, 0, 0),
    )
    monkeypatch.setattr(render_service, "WORKSPACE_DIR", workspace)
    keyframes = [
        {"time_seconds": 0, "x": 150, "y": 500, "scale": 1, "rotation_degrees": 0, "opacity": 0},
        {"time_seconds": 0.2, "x": 150, "y": 500, "scale": 1, "rotation_degrees": 0, "opacity": 1},
        {"time_seconds": 2.2, "x": 900, "y": 500, "scale": 1, "rotation_degrees": 0, "opacity": 1},
        {"time_seconds": 3, "x": 900, "y": 500, "scale": 1, "rotation_degrees": 0, "opacity": 1},
    ]
    response = client.post(
        render_url(project_id, chapter_id),
        json={"scenes": [{
            "scene_id": scene_id,
            "image_filename": "background.png",
            "duration_seconds": 3,
            "character_animation": {"sprite_filename": "sprite.png", "keyframes": keyframes},
        }]},
    )
    assert response.status_code == 201, response.text
    video_path = workspace / response.json()["relative_path"]
    duration_result = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(video_path)],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    assert float(duration_result.stdout.strip()) == pytest.approx(3.0, abs=0.08)

    frames_result = subprocess.run(
        [
            ffmpeg, "-v", "error", "-i", str(video_path),
            "-vf", "select='eq(n,6)+eq(n,30)+eq(n,66)'", "-fps_mode", "passthrough",
            "-frames:v", "3", "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
        ],
        capture_output=True,
        check=True,
        timeout=60,
    )
    frame_size = 1280 * 720 * 3
    assert len(frames_result.stdout) == frame_size * 3
    centroids = []
    for frame_index in range(3):
        frame = frames_result.stdout[frame_index * frame_size:(frame_index + 1) * frame_size]
        red_pixels = [
            pixel_index // 3
            for pixel_index in range(0, len(frame), 3)
            if frame[pixel_index] > 170 and frame[pixel_index + 1] < 90 and frame[pixel_index + 2] < 90
        ]
        assert red_pixels, f"No visible character sprite found in sampled frame {frame_index}."
        centroids.append(sum(pixel % 1280 for pixel in red_pixels) / len(red_pixels))
    assert centroids[0] < centroids[1] < centroids[2]
    assert centroids[2] - centroids[0] > 400


def test_real_ffmpeg_sprite_sheet_changes_frames_and_preserves_duration(tmp_path, monkeypatch):
    ffmpeg = render_service.find_ffmpeg()
    if not ffmpeg:
        pytest.skip("FFmpeg is not available for the local sprite-sheet integration test.")
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        possible_probe = Path(ffmpeg).with_name("ffprobe.exe" if Path(ffmpeg).suffix.lower() == ".exe" else "ffprobe")
        if possible_probe.is_file():
            ffprobe = str(possible_probe)
    if not ffprobe:
        pytest.skip("FFprobe is not available to verify rendered media metadata.")

    project_id, chapter_id, scene_id = create_scene("Sprite sheet integration", "Episode", "Walk", 2)
    workspace = tmp_path / "sprite-sheet-workspace"
    images = workspace / "assets" / "images"
    images.mkdir(parents=True)
    write_rgba_png(images / "background.png", 32, 24, lambda _x, _y: (20, 50, 170, 255))
    colors = [(240, 30, 20), (30, 230, 40), (30, 60, 240), (240, 220, 20)]

    def sheet_pixel(x, y):
        local_x, local_y = x % 32, y % 32
        if math.hypot(local_x - 16, local_y - 16) > 13:
            return (0, 0, 0, 0)
        return (*colors[x // 32], 255)

    write_rgba_png(images / "walk_sheet.png", 128, 32, sheet_pixel)
    monkeypatch.setattr(render_service, "WORKSPACE_DIR", workspace)
    keyframes = [
        {"time_seconds": 0, "x": 640, "y": 360, "scale": 1, "rotation_degrees": 0, "opacity": 1},
        {"time_seconds": 1.5, "x": 640, "y": 360, "scale": 1, "rotation_degrees": 0, "opacity": 1},
    ]
    response = client.post(render_url(project_id, chapter_id), json={"scenes": [{
        "scene_id": scene_id,
        "image_filename": "background.png",
        "duration_seconds": 1.5,
        "character_animation": {
            "sprite_filename": "walk_sheet.png",
            "keyframes": keyframes,
            "sprite_sheet": {"frame_width": 32, "frame_height": 32, "columns": 4, "rows": 1},
            "animation_state": "walk",
            "animation_fps": 4,
            "playback_speed": 1,
            "loop": True,
            "facing": "right",
        },
    }]})
    assert response.status_code == 201, response.text
    video_path = workspace / response.json()["relative_path"]
    duration_result = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(video_path)],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    assert float(duration_result.stdout.strip()) == pytest.approx(1.5, abs=0.08)

    frames_result = subprocess.run(
        [
            ffmpeg, "-v", "error", "-i", str(video_path),
            "-vf", "select='eq(n,0)+eq(n,6)+eq(n,12)+eq(n,18)'", "-fps_mode", "passthrough",
            "-frames:v", "4", "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
        ],
        capture_output=True,
        check=True,
        timeout=60,
    )
    frame_size = 1280 * 720 * 3
    assert len(frames_result.stdout) == frame_size * 4
    center = (360 * 1280 + 640) * 3
    sampled_colors = [
        tuple(frames_result.stdout[index * frame_size + center:index * frame_size + center + 3])
        for index in range(4)
    ]
    assert sampled_colors[0][0] > sampled_colors[0][1] * 2
    assert sampled_colors[1][1] > sampled_colors[1][0] * 2
    assert sampled_colors[2][2] > sampled_colors[2][0] * 2
    assert sampled_colors[3][0] > sampled_colors[3][2] * 2


def test_real_ffmpeg_facial_expression_and_dialogue_mouth_changes_are_visible(tmp_path, monkeypatch):
    ffmpeg = render_service.find_ffmpeg()
    if not ffmpeg:
        pytest.skip("FFmpeg is not available for the facial animation integration test.")
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        possible_probe = Path(ffmpeg).with_name("ffprobe.exe" if Path(ffmpeg).suffix.lower() == ".exe" else "ffprobe")
        if possible_probe.is_file():
            ffprobe = str(possible_probe)
    if not ffprobe:
        pytest.skip("FFprobe is not available to verify rendered media metadata.")

    project_id, chapter_id, scene_id = create_scene("Facial FFmpeg integration", "Episode", "Dialogue", 2)
    entry = create_screenplay_entry(project_id, chapter_id, scene_id)
    workspace = tmp_path / "facial-animation-workspace"
    images = workspace / "assets" / "images"
    images.mkdir(parents=True)
    write_rgba_png(images / "background.png", 32, 24, lambda _x, _y: (20, 50, 170, 255))
    write_rgba_png(
        images / "hero.png", 32, 40,
        lambda x, y: (240, 30, 20, 255) if math.hypot(x - 16, y - 20) <= 15 else (0, 0, 0, 0),
    )

    def patch_png(color, min_y, max_y):
        return lambda x, y: (*color, 255) if 13 <= x <= 19 and min_y <= y <= max_y else (0, 0, 0, 0)

    write_rgba_png(images / "happy.png", 32, 40, patch_png((20, 235, 30), 7, 12))
    write_rgba_png(images / "sad.png", 32, 40, patch_png((240, 220, 20), 7, 12))
    write_rgba_png(images / "open.png", 32, 40, patch_png((20, 50, 240), 23, 28))
    write_rgba_png(images / "closed.png", 32, 40, patch_png((240, 240, 240), 23, 28))
    monkeypatch.setattr(render_service, "WORKSPACE_DIR", workspace)
    response = client.post(render_url(project_id, chapter_id), json={"scenes": [{
        "scene_id": scene_id,
        "image_filename": "background.png",
        "duration_seconds": 1.5,
        "character_animation": {
            "sprite_filename": "hero.png",
            "keyframes": [
                {"time_seconds": 0, "x": 640, "y": 360, "scale": 1, "rotation_degrees": 0, "opacity": 1},
                {"time_seconds": 1.5, "x": 640, "y": 360, "scale": 1, "rotation_degrees": 0, "opacity": 1},
            ],
            "facial_animation": {
                "expression_overlays": {"happy": "happy.png", "sad": "sad.png"},
                "expression_keyframes": [
                    {"time_seconds": 0, "expression": "happy"},
                    {"time_seconds": 0.75, "expression": "sad"},
                ],
                "mouth_overlays": {"open": "open.png", "closed": "closed.png"},
                "dialogue_timings": [{
                    "screenplay_entry_id": entry["id"],
                    "start_time_seconds": 0.2,
                    "duration_seconds": 1.1,
                }],
                "mouth_sequence": ["open", "closed"],
                "mouth_state_duration_seconds": 0.2,
            },
        },
    }]})
    assert response.status_code == 201, response.text
    video_path = workspace / response.json()["relative_path"]
    duration_result = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(video_path)],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    assert float(duration_result.stdout.strip()) == pytest.approx(1.5, abs=0.08)
    samples = subprocess.run(
        [
            ffmpeg, "-v", "error", "-i", str(video_path),
            "-vf", "select='eq(n,6)+eq(n,12)+eq(n,24)'", "-fps_mode", "passthrough",
            "-frames:v", "3", "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
        ],
        capture_output=True,
        check=True,
        timeout=60,
    )
    frame_size = 1280 * 720 * 3
    assert len(samples.stdout) == frame_size * 3

    def pixel(frame_number, x, y):
        offset = frame_number * frame_size + (y * 1280 + x) * 3
        return tuple(samples.stdout[offset:offset + 3])

    happy = pixel(0, 640, 350)
    mouth_open = pixel(0, 640, 366)
    mouth_closed = pixel(1, 640, 366)
    sad = pixel(2, 640, 350)
    assert happy[1] > happy[0] * 2
    assert sad[0] > sad[2] * 2
    assert mouth_open[2] > mouth_open[0] * 2
    assert min(mouth_closed) > 200
