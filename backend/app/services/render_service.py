import os
import shutil
import subprocess
import tempfile
import math
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import WORKSPACE_DIR
from app.models.scene import Scene
from app.models.screenplay_entry import ScreenplayEntry
from app.schemas.chapter_render import (
    CharacterAnimationKeyframe,
    ChapterRenderRequest,
    FacialAnimation,
    SpriteSheetConfig,
)
from app.services.outline_service import require_chapter


SUPPORTED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
IMAGE_SIGNATURES = {
    ".png": lambda header: header.startswith(b"\x89PNG\r\n\x1a\n"),
    ".jpg": lambda header: header.startswith(b"\xff\xd8\xff"),
    ".jpeg": lambda header: header.startswith(b"\xff\xd8\xff"),
    ".webp": lambda header: header.startswith(b"RIFF") and header[8:12] == b"WEBP",
    ".bmp": lambda header: header.startswith(b"BM"),
}
FRAME_RATE = 24
FRAME_WIDTH = 1280
FRAME_HEIGHT = 720
DEFAULT_SCENE_DURATION_SECONDS = 5
FFMPEG_TIMEOUT_SECONDS = 1800
WINDOWS_FFMPEG_RELATIVE_PATH = Path(
    "Microsoft/WinGet/Packages/Gyan.FFmpeg.Shared_Microsoft.Winget.Source_8wekyb3d8bbwe"
) / "ffmpeg-9.1-full_build-shared/bin/ffmpeg.exe"


def find_ffmpeg() -> str | None:
    executable = shutil.which("ffmpeg")
    if executable:
        return str(Path(executable).resolve())

    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        return None
    fallback = Path(local_app_data) / WINDOWS_FFMPEG_RELATIVE_PATH
    if fallback.is_file():
        return str(fallback.resolve())
    return None


def _resolve_image(images_dir: Path, filename: str) -> Path:
    supplied = Path(filename)
    if (
        supplied.is_absolute()
        or supplied.name != filename
        or filename in {".", ".."}
        or "\x00" in filename
        or "/" in filename
        or "\\" in filename
    ):
        raise HTTPException(status_code=422, detail="Image filename must be a safe filename.")
    if supplied.suffix.lower() not in SUPPORTED_IMAGE_EXTENSIONS:
        raise HTTPException(status_code=422, detail="Unsupported image file type.")

    root = images_dir.resolve()
    workspace_root = Path(WORKSPACE_DIR).resolve()
    if not root.is_relative_to(workspace_root):
        raise HTTPException(status_code=422, detail="Image directory must remain inside the workspace.")
    candidate = images_dir / filename
    try:
        resolved = candidate.resolve(strict=True)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Image file not found: {filename}") from None
    if candidate.is_symlink() or resolved.parent != root or not resolved.is_file():
        raise HTTPException(status_code=422, detail="Image file must be inside workspace/assets/images.")
    try:
        with resolved.open("rb") as image_file:
            header = image_file.read(12)
    except OSError as exc:
        raise HTTPException(status_code=422, detail=f"Image file cannot be read: {filename}") from exc
    if not IMAGE_SIGNATURES[supplied.suffix.lower()](header):
        raise HTTPException(status_code=422, detail=f"Image file is invalid: {filename}")
    return resolved


def _resolve_transparent_sprite(
    images_dir: Path,
    filename: str,
    sprite_sheet: SpriteSheetConfig | None = None,
) -> tuple[Path, int, int]:
    if Path(filename).suffix.lower() != ".png":
        raise HTTPException(status_code=422, detail="Character sprites must be transparent PNG files.")
    path = _resolve_image(images_dir, filename)
    try:
        with path.open("rb") as sprite_file:
            header = sprite_file.read(26)
    except OSError as exc:
        raise HTTPException(status_code=422, detail=f"Character sprite cannot be read: {filename}") from exc
    if header[25] not in {4, 6}:
        raise HTTPException(
            status_code=422,
            detail="Character sprite PNG must include an alpha channel (RGBA or grayscale-alpha).",
        )
    width = int.from_bytes(header[16:20], "big")
    height = int.from_bytes(header[20:24], "big")
    if width < 1 or height < 1:
        raise HTTPException(status_code=422, detail="Character sprite dimensions are invalid.")
    if sprite_sheet is not None and (
        width != sprite_sheet.frame_width * sprite_sheet.columns
        or height != sprite_sheet.frame_height * sprite_sheet.rows
    ):
        raise HTTPException(
            status_code=422,
            detail=(
                "Sprite sheet dimensions must exactly match its configured frame width, "
                "height, rows and columns."
            ),
        )
    return path, width, height


def _number(value: float) -> str:
    return f"{value:.6f}".rstrip("0").rstrip(".") or "0"


def _keyframe_expression(
    keyframes: list[CharacterAnimationKeyframe], property_name: str, time_variable: str = "t"
) -> str:
    values = [getattr(frame, property_name) for frame in keyframes]
    expression = _number(values[-1])
    for index in range(len(keyframes) - 2, -1, -1):
        start = keyframes[index]
        end = keyframes[index + 1]
        start_value = _number(values[index])
        difference = _number(values[index + 1] - values[index])
        interval = _number(end.time_seconds - start.time_seconds)
        segment = f"({start_value}+({difference})*({time_variable}-{_number(start.time_seconds)})/{interval})"
        expression = f"if(lt({time_variable},{_number(end.time_seconds)}),{segment},{expression})"
    return f"if(lte({time_variable},0),{_number(values[0])},{expression})"


def _facial_layers(
    db: Session,
    scene_id: int,
    facial: FacialAnimation | None,
    images_dir: Path,
    sprite_dimensions: tuple[int, int],
    duration: float,
) -> list[tuple[Path, list[tuple[float, float]]]]:
    if facial is None:
        return []
    frame_width, frame_height = sprite_dimensions
    expression_paths: dict[str, Path] = {}
    mouth_paths: dict[str, Path] = {}
    for state, filename in facial.expression_overlays.items():
        path, width, height = _resolve_transparent_sprite(images_dir, filename)
        if (width, height) != (frame_width, frame_height):
            raise HTTPException(status_code=422, detail="Expression overlays must match the character frame dimensions.")
        expression_paths[state] = path
    for state, filename in facial.mouth_overlays.items():
        path, width, height = _resolve_transparent_sprite(images_dir, filename)
        if (width, height) != (frame_width, frame_height):
            raise HTTPException(status_code=422, detail="Mouth overlays must match the character frame dimensions.")
        mouth_paths[state] = path

    expression_intervals: dict[str, list[tuple[float, float]]] = {}
    for index, cue in enumerate(facial.expression_keyframes):
        if cue.time_seconds >= duration:
            raise HTTPException(status_code=422, detail="Expression changes must start before the scene ends.")
        if cue.expression not in expression_paths:
            raise HTTPException(status_code=422, detail=f"Add an image overlay for the {cue.expression} expression.")
        end = facial.expression_keyframes[index + 1].time_seconds if index + 1 < len(facial.expression_keyframes) else duration
        if end > cue.time_seconds:
            expression_intervals.setdefault(cue.expression, []).append((cue.time_seconds, end))

    timings = facial.dialogue_timings
    if timings:
        entry_ids = [timing.screenplay_entry_id for timing in timings]
        entries = db.query(ScreenplayEntry).filter(ScreenplayEntry.id.in_(entry_ids)).all()
        valid_entries = {
            entry.id for entry in entries
            if entry.scene_id == scene_id and entry.entry_type in {"dialogue", "narration"}
        }
        if valid_entries != set(entry_ids):
            raise HTTPException(
                status_code=422,
                detail="Dialogue timing must reference dialogue or narration entries from this scene.",
            )

    mouth_intervals: dict[str, list[tuple[float, float]]] = {}
    for timing in timings:
        start = timing.start_time_seconds
        end = start + timing.duration_seconds
        if end > duration + 1e-6:
            raise HTTPException(status_code=422, detail="Dialogue timing cannot extend beyond the scene duration.")
        if not facial.mouth_sequence:
            raise HTTPException(status_code=422, detail="Choose at least one mouth state for timed dialogue.")
        step = facial.mouth_state_duration_seconds
        state_index = 0
        cue_start = start
        while cue_start < end - 1e-6:
            cue_end = min(cue_start + step, end)
            state = facial.mouth_sequence[state_index % len(facial.mouth_sequence)]
            if state not in mouth_paths:
                raise HTTPException(status_code=422, detail=f"Add an image overlay for the {state} mouth state.")
            mouth_intervals.setdefault(state, []).append((cue_start, cue_end))
            cue_start = cue_end
            state_index += 1

    layers: list[tuple[Path, list[tuple[float, float]]]] = []
    for state, intervals in expression_intervals.items():
        layers.append((expression_paths[state], intervals))
    for state, intervals in mouth_intervals.items():
        layers.append((mouth_paths[state], intervals))
    return layers


def _animated_filter_graph(
    frame_count: int,
    keyframes: list[CharacterAnimationKeyframe],
    sprite_width: int,
    sprite_height: int,
    sprite_sheet: SpriteSheetConfig | None = None,
    animation_fps: float = 8,
    playback_speed: float = 1,
    loop: bool = True,
    facing: str = "right",
    facial_layers: list[tuple[Path, list[tuple[float, float]]]] | None = None,
) -> tuple[str, int]:
    frame_width = sprite_sheet.frame_width if sprite_sheet else sprite_width
    frame_height = sprite_sheet.frame_height if sprite_sheet else sprite_height
    base_scale = min(1.0, 360 / max(frame_width, frame_height))
    base_width = max(2, int(frame_width * base_scale) // 2 * 2)
    base_height = max(2, int(frame_height * base_scale) // 2 * 2)
    max_scale = max(frame.scale for frame in keyframes)
    canvas_size = max(
        base_width,
        base_height,
        math.ceil(math.hypot(base_width, base_height) * max_scale),
    )
    canvas_size = max(2, canvas_size + canvas_size % 2)
    center = _number(canvas_size / 2)

    x_expression = _keyframe_expression(keyframes, "x")
    y_expression = _keyframe_expression(keyframes, "y")
    scale_expression = _keyframe_expression(keyframes, "scale", "T")
    rotation_expression = _keyframe_expression(keyframes, "rotation_degrees", "T")
    opacity_expression = _keyframe_expression(keyframes, "opacity", "T")
    angle = f"(({rotation_expression})*PI/180)"
    sample_x = (
        f"({center}+((X-{center})*cos({angle})+(Y-{center})*sin({angle}))"
        f"/({scale_expression}))"
    )
    sample_y = (
        f"({center}-(X-{center})*sin({angle})/({scale_expression})"
        f"+(Y-{center})*cos({angle})/({scale_expression}))"
    )
    frame_count_text = str(frame_count)
    character_input = "format=rgba"
    if sprite_sheet is not None:
        frame_number = f"floor(n*{_number(animation_fps)}*{_number(playback_speed)}/{FRAME_RATE})"
        if loop:
            frame_number = f"mod({frame_number},{sprite_sheet.columns})"
        else:
            frame_number = f"min({frame_number},{sprite_sheet.columns - 1})"
        character_input = (
            f"crop=w={sprite_sheet.frame_width}:h={sprite_sheet.frame_height}:"
            f"x='{frame_number}*{sprite_sheet.frame_width}':"
            f"y={sprite_sheet.state_row * sprite_sheet.frame_height}:exact=1,"
            + ("hflip," if facing == "left" else "")
            + "format=rgba"
        )
    graph_parts = [
        f"[0:v]scale={FRAME_WIDTH}:{FRAME_HEIGHT}:force_original_aspect_ratio=increase,"
        f"crop={FRAME_WIDTH}:{FRAME_HEIGHT},"
        f"zoompan=z='min(zoom+0.0005,1.08)':"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d={frame_count_text}:s={FRAME_WIDTH}x{FRAME_HEIGHT}:fps={FRAME_RATE},"
        "setsar=1,format=rgba,setpts=PTS-STARTPTS[background];"
        f"[1:v]{character_input}[spriteframe];"
    ]
    current_sprite_label = "spriteframe"
    for layer_index, (_path, intervals) in enumerate(facial_layers or []):
        input_index = layer_index + 2
        overlay_label = f"face{layer_index}"
        composed_label = f"spriteface{layer_index}"
        enable = "+".join(
            f"between(t,{_number(start)},{_number(end)})" for start, end in intervals
        )
        graph_parts.append(
            f"[{input_index}:v]format=rgba[faceimage{layer_index}];"
            f"[{current_sprite_label}][faceimage{layer_index}]overlay=x=0:y=0:"
            f"eval=frame:shortest=1:enable='{enable}'[{composed_label}];"
        )
        current_sprite_label = composed_label
    graph_parts.append(
        f"[{current_sprite_label}]scale={base_width}:{base_height},"
        f"pad={canvas_size}:{canvas_size}:(ow-iw)/2:(oh-ih)/2:color=black@0,"
        f"geq=r='r({sample_x},{sample_y})':"
        f"g='g({sample_x},{sample_y})':"
        f"b='b({sample_x},{sample_y})':"
        f"a='alpha({sample_x},{sample_y})*({opacity_expression})',"
        f"setpts=PTS-STARTPTS[character];"
        f"[background][character]overlay="
        f"x='({x_expression})-overlay_w/2':y='({y_expression})-overlay_h/2':"
        f"eval=frame:shortest=1,format=yuv420p[output]"
    )
    graph = "".join(graph_parts)
    return graph, canvas_size


def _render_animated_scene(
    ffmpeg: str,
    background_path: Path,
    sprite_path: Path,
    sprite_width: int,
    sprite_height: int,
    duration: float,
    keyframes: list[CharacterAnimationKeyframe],
    sprite_sheet: SpriteSheetConfig | None,
    animation_fps: float,
    playback_speed: float,
    loop: bool,
    facing: str,
    facial_layers: list[tuple[Path, list[tuple[float, float]]]],
    output_path: Path,
) -> None:
    frame_count = max(1, round(duration * FRAME_RATE))
    if keyframes[-1].time_seconds > duration:
        raise HTTPException(
            status_code=422,
            detail="Character keyframes cannot extend beyond the scene duration.",
        )
    graph, _canvas_size = _animated_filter_graph(
        frame_count,
        keyframes,
        sprite_width,
        sprite_height,
        sprite_sheet,
        animation_fps,
        playback_speed,
        loop,
        facing,
        facial_layers,
    )
    input_args = [
        "-loop", "1", "-framerate", str(FRAME_RATE), "-i", str(background_path),
        "-loop", "1", "-framerate", str(FRAME_RATE), "-i", str(sprite_path),
    ]
    for face_path, _intervals in facial_layers:
        input_args.extend(["-loop", "1", "-framerate", str(FRAME_RATE), "-i", str(face_path)])
    result = subprocess.run(
        [ffmpeg, "-y", *input_args,
            "-filter_complex", graph, "-map", "[output]", "-frames:v", str(frame_count),
            "-r", str(FRAME_RATE), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an",
            str(output_path),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=FFMPEG_TIMEOUT_SECONDS,
    )
    if result.returncode != 0:
        raise HTTPException(
            status_code=502,
            detail=f"FFmpeg could not animate the scene. {result.stderr[-1000:]}",
        )


def render_chapter(
    db: Session,
    project_id: int,
    chapter_id: int,
    payload: ChapterRenderRequest,
) -> dict:
    require_chapter(db, project_id, chapter_id)
    scene_ids = [assignment.scene_id for assignment in payload.scenes]
    if len(scene_ids) != len(set(scene_ids)):
        raise HTTPException(status_code=422, detail="A scene may only be assigned one image.")

    scenes = (
        db.query(Scene)
        .filter(Scene.chapter_id == chapter_id, Scene.id.in_(scene_ids))
        .all()
    )
    if len(scenes) != len(scene_ids):
        raise HTTPException(status_code=422, detail="Every scene must belong to this chapter and project.")
    scene_by_id = {scene.id: scene for scene in scenes}
    assignments = {assignment.scene_id: assignment for assignment in payload.scenes}
    ordered_scenes = sorted(scenes, key=lambda scene: (scene.position, scene.id))

    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        raise HTTPException(status_code=503, detail="FFmpeg was not found. Install FFmpeg and try again.")

    workspace = Path(WORKSPACE_DIR)
    images_dir = workspace / "assets" / "images"
    image_paths = {
        scene.id: _resolve_image(images_dir, assignments[scene.id].image_filename)
        for scene in ordered_scenes
    }
    sprite_data = {}
    facial_data = {}
    for scene in ordered_scenes:
        animation = assignments[scene.id].character_animation
        if animation is not None:
            sprite_data[scene.id] = _resolve_transparent_sprite(
                images_dir, animation.sprite_filename, animation.sprite_sheet
            )
            duration = assignments[scene.id].duration_seconds
            if duration is None:
                duration = scene.estimated_duration_seconds or DEFAULT_SCENE_DURATION_SECONDS
            if animation.keyframes[-1].time_seconds > duration:
                raise HTTPException(
                    status_code=422,
                    detail=f"Character keyframes cannot extend beyond scene {scene.id}'s duration.",
                )
            sprite_width, sprite_height = sprite_data[scene.id][1:]
            face_dimensions = (
                (animation.sprite_sheet.frame_width, animation.sprite_sheet.frame_height)
                if animation.sprite_sheet is not None
                else (sprite_width, sprite_height)
            )
            facial_data[scene.id] = _facial_layers(
                db,
                scene.id,
                animation.facial_animation,
                images_dir,
                face_dimensions,
                duration,
            )

    renders_dir = workspace / "renders"
    temp_root = workspace / "temp"
    try:
        renders_dir.mkdir(parents=True, exist_ok=True)
        temp_root.mkdir(parents=True, exist_ok=True)
        workspace_root = workspace.resolve()
        if not renders_dir.resolve().is_relative_to(workspace_root):
            raise HTTPException(status_code=500, detail="Render output directory must remain inside the workspace.")
        if not temp_root.resolve().is_relative_to(workspace_root):
            raise HTTPException(status_code=500, detail="Temporary directory must remain inside the workspace.")
    except HTTPException:
        raise
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"Unable to prepare render folders: {exc}") from exc

    output_name = f"chapter_{chapter_id}_{uuid4().hex}.mp4"
    output_path = renders_dir / output_name
    temp_dir = Path(tempfile.mkdtemp(prefix="chapter-render-", dir=temp_root))
    try:
        clip_paths: list[Path] = []
        for index, scene in enumerate(ordered_scenes, start=1):
            assignment = assignments[scene.id]
            duration = assignment.duration_seconds
            if duration is None:
                duration = scene.estimated_duration_seconds or DEFAULT_SCENE_DURATION_SECONDS
            frame_count = max(1, round(duration * FRAME_RATE))
            clip_path = temp_dir / f"scene-{index:04d}.mp4"
            filter_graph = (
                f"scale={FRAME_WIDTH}:{FRAME_HEIGHT}:force_original_aspect_ratio=increase,"
                f"crop={FRAME_WIDTH}:{FRAME_HEIGHT},"
                "zoompan=z='min(zoom+0.0005,1.08)':"
                "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                f"d={frame_count}:s={FRAME_WIDTH}x{FRAME_HEIGHT}:fps={FRAME_RATE},"
                "format=yuv420p"
            )
            animation = assignment.character_animation
            if animation is not None:
                sprite_path, sprite_width, sprite_height = sprite_data[scene.id]
                _render_animated_scene(
                    ffmpeg,
                    image_paths[scene.id],
                    sprite_path,
                    sprite_width,
                    sprite_height,
                    duration,
                    animation.keyframes,
                    animation.sprite_sheet,
                    animation.animation_fps,
                    animation.playback_speed,
                    animation.loop,
                    animation.facing,
                    facial_data.get(scene.id, []),
                    clip_path,
                )
            else:
                result = subprocess.run(
                    [
                        ffmpeg, "-y", "-loop", "1", "-i", str(image_paths[scene.id]),
                        "-vf", filter_graph, "-frames:v", str(frame_count),
                        "-r", str(FRAME_RATE), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-an", str(clip_path),
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                    timeout=FFMPEG_TIMEOUT_SECONDS,
                )
            if animation is None and result.returncode != 0:
                error_text = result.stderr[-1000:]
                if any(
                    marker in error_text.lower()
                    for marker in ("invalid data found", "could not find codec parameters", "error while decoding")
                ):
                    raise HTTPException(
                        status_code=422,
                        detail=f"Image file could not be decoded: {assignments[scene.id].image_filename}",
                    )
                raise HTTPException(
                    status_code=502,
                    detail=f"FFmpeg could not render scene {scene.id}. {error_text}",
                )
            clip_paths.append(clip_path)

        manifest_path = temp_dir / "clips.txt"
        manifest_lines = []
        for path in clip_paths:
            manifest_name = path.as_posix().replace("'", "'\\''")
            manifest_lines.append(f"file '{manifest_name}'\n")
        manifest_path.write_text("".join(manifest_lines), encoding="utf-8")
        result = subprocess.run(
            [
                ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(manifest_path),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FRAME_RATE),
                "-movflags", "+faststart", str(output_path),
            ],
            capture_output=True,
            text=True,
            check=False,
            timeout=FFMPEG_TIMEOUT_SECONDS,
        )
        if result.returncode != 0:
            raise HTTPException(
                status_code=500,
                detail=f"FFmpeg could not combine the scene clips. {result.stderr[-1000:]}",
            )
        if not output_path.is_file():
            raise HTTPException(status_code=500, detail="FFmpeg did not create the chapter video.")
        return {
            "project_id": project_id,
            "chapter_id": chapter_id,
            "filename": output_name,
            "relative_path": f"renders/{output_name}",
            "scene_count": len(ordered_scenes),
        }
    except HTTPException:
        output_path.unlink(missing_ok=True)
        raise
    except FileNotFoundError as exc:
        output_path.unlink(missing_ok=True)
        raise HTTPException(status_code=503, detail="FFmpeg executable could not be started.") from exc
    except subprocess.TimeoutExpired as exc:
        output_path.unlink(missing_ok=True)
        raise HTTPException(status_code=504, detail="Chapter rendering timed out.") from exc
    except OSError as exc:
        output_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"Chapter rendering failed: {exc}") from exc
    finally:
        try:
            resolved_temp = temp_dir.resolve()
            resolved_root = temp_root.resolve()
            if resolved_temp.parent == resolved_root and temp_dir.name.startswith("chapter-render-"):
                shutil.rmtree(resolved_temp, ignore_errors=True)
        except OSError:
            pass
