import re
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.config import WORKSPACE_DIR
from app.schemas.chapter_render import ChapterRenderRequest, ChapterRenderResponse
from app.services.render_service import render_chapter


router = APIRouter(tags=["rendering"])


@router.post(
    "/api/projects/{project_id}/chapters/{chapter_id}/render",
    response_model=ChapterRenderResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_chapter_render(
    project_id: int,
    chapter_id: int,
    payload: ChapterRenderRequest,
    db: Session = Depends(get_db),
):
    return render_chapter(db, project_id, chapter_id, payload)


@router.get("/api/renders/{filename}", response_class=FileResponse)
def read_rendered_video(filename: str):
    if not re.fullmatch(r"chapter_\d+_[0-9a-f]{32}\.mp4", filename):
        raise HTTPException(status_code=404, detail="Rendered video not found.")

    renders_dir = Path(WORKSPACE_DIR) / "renders"
    root = renders_dir.resolve()
    try:
        root.relative_to(Path(WORKSPACE_DIR).resolve())
    except ValueError:
        raise HTTPException(status_code=404, detail="Rendered video not found.") from None
    candidate = renders_dir / filename
    try:
        resolved = candidate.resolve(strict=True)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Rendered video not found.") from None
    if candidate.is_symlink() or resolved.parent != root or not resolved.is_file():
        raise HTTPException(status_code=404, detail="Rendered video not found.")
    return FileResponse(
        resolved,
        media_type="video/mp4",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )
