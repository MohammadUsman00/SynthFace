from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from ..config import OUTPUT_DIR
from ..pipeline import video_compose

router = APIRouter(tags=["export"])


class ExportBody(BaseModel):
    job_id: str
    resolution: str = "720p"
    fps: int = Field(25, ge=12, le=60)
    format: str = "mp4"  # mp4 | webm | gif


@router.post("/api/export")
def export_video(body: ExportBody) -> dict:
    base = OUTPUT_DIR / f"{body.job_id}_out.mp4"
    if not base.is_file():
        raise HTTPException(404, detail="result not found for job")

    ext = ".mp4" if body.format.lower() == "mp4" else f".{body.format.lower()}"
    out = OUTPUT_DIR / f"{body.job_id}_export{ext}"
    try:
        video_compose.reencode(base, out, resolution=body.resolution, fps=body.fps, fmt=body.format.lower())
    except Exception as e:
        raise HTTPException(500, detail=str(e)) from e

    return {"path": str(out), "job_id": body.job_id, "filename": out.name}


@router.get("/api/export/download/{job_id}")
def download_export_file(job_id: str, format: str = "mp4"):
    ext = format.lower()
    if ext == "mp4":
        path = OUTPUT_DIR / f"{job_id}_export.mp4"
        mt = "video/mp4"
    elif ext in ("webm",):
        path = OUTPUT_DIR / f"{job_id}_export.webm"
        mt = "video/webm"
    elif ext == "gif":
        path = OUTPUT_DIR / f"{job_id}_export.gif"
        mt = "image/gif"
    else:
        raise HTTPException(400, detail="bad format")
    if not path.is_file():
        raise HTTPException(404, detail="export not found — run POST /api/export first")
    return FileResponse(path, media_type=mt, filename=f"synthface_export.{ext}")
