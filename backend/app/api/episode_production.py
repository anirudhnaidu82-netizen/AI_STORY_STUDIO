from fastapi import APIRouter, HTTPException

from app.services.episode_production_service import EPISODE_FILE, get_production_workspace

router = APIRouter(prefix="/api/production", tags=["episode production"])


@router.get("/ep01")
def episode_one_workspace():
    if not EPISODE_FILE.is_file():
        raise HTTPException(status_code=404, detail="Episode 1 production file is missing.")
    return get_production_workspace()
