import threading
import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..config import INLINE_GENERATION
from ..pipeline.runner import run_generation
from ..redis_job import get_job, set_job

router = APIRouter(tags=["generate"])


class GenerateBody(BaseModel):
    photo_path: str
    audio_path: str
    face_crop_path: str | None = None
    emotion: str = "neutral"
    model: str = "fomm_wav2lip"  # fomm_wav2lip | wav2lip_only | sadtalker
    bg_mode: str = "remove"  # remove | blur | custom | keep
    yaw: float = 0.0
    pitch: float = 0.0
    roll: float = 0.0
    expression_intensity: float = Field(65.0, ge=0, le=100)
    resolution: str = "720p"
    fps: int = Field(25, ge=12, le=60)
    export_format: str = "mp4"
    custom_bg_path: str | None = None


def _validate_paths(body: GenerateBody) -> None:
    photo = Path(body.photo_path)
    audio = Path(body.audio_path)
    if not photo.is_file():
        raise HTTPException(400, detail=f"photo not found: {photo}")
    if not audio.is_file():
        raise HTTPException(400, detail=f"audio not found: {audio}")
    if body.custom_bg_path:
        bgp = Path(body.custom_bg_path)
        if not bgp.is_file():
            raise HTTPException(400, detail=f"background file not found: {bgp}")
    if body.face_crop_path:
        fc = Path(body.face_crop_path)
        if not fc.is_file():
            raise HTTPException(400, detail=f"face_crop_path not found: {fc}")


def _dispatch_generation(body: GenerateBody) -> dict:
    _validate_paths(body)

    job_id = uuid.uuid4().hex
    set_job(
        job_id,
        status="queued",
        stage="queued",
        progress=0,
        message="",
        error="",
        photo_path=body.photo_path,
        audio_path=body.audio_path,
        result_path="",
        extra=body.model_dump(),
    )
    payload = {
        "photo_path": body.photo_path,
        "audio_path": body.audio_path,
        "face_crop_path": body.face_crop_path,
        "emotion": body.emotion,
        "model": body.model,
        "bg_mode": body.bg_mode,
        "yaw": body.yaw,
        "pitch": body.pitch,
        "roll": body.roll,
        "expression_intensity": body.expression_intensity,
        "resolution": body.resolution,
        "fps": body.fps,
        "format": body.export_format,
        "custom_bg_path": body.custom_bg_path,
    }
    if INLINE_GENERATION:
        threading.Thread(target=run_generation, args=(job_id, payload), daemon=True).start()
    else:
        from ..tasks import generate_task

        generate_task.delay(job_id, payload)
    return {"job_id": job_id}


@router.post("/api/generate")
def start_generation(body: GenerateBody) -> dict:
    return _dispatch_generation(body)


@router.post("/api/generate/fomm-wav2lip")
def start_generation_fomm_wav2lip(body: GenerateBody) -> dict:
    return _dispatch_generation(body.model_copy(update={"model": "fomm_wav2lip"}))


@router.post("/api/generate/wav2lip-only")
def start_generation_wav2lip_only(body: GenerateBody) -> dict:
    return _dispatch_generation(body.model_copy(update={"model": "wav2lip_only"}))


@router.post("/api/generate/sadtalker")
def start_generation_sadtalker(body: GenerateBody) -> dict:
    return _dispatch_generation(body.model_copy(update={"model": "sadtalker"}))


@router.get("/api/job/{job_id}/status")
def job_status(job_id: str) -> dict:
    data = get_job(job_id)
    if not data:
        raise HTTPException(404, detail="unknown job")
    progress = int(data.get("progress", "0") or 0)
    status = data.get("status", "")
    stage = data.get("stage", "")
    err = data.get("error", "")
    est = None
    if status == "running" and progress < 100:
        est = max(1, int((100 - progress) * 0.08))
    return {
        "job_id": job_id,
        "status": status,
        "stage": stage,
        "progress": progress,
        "error": err or None,
        "result_path": data.get("result_path") or None,
        "estimated_seconds_remaining": est,
    }


@router.get("/api/models")
def list_models() -> dict:
    """Model IDs accepted by POST /api/generate (see `model` field)."""
    return {
        "models": [
            {
                "id": "fomm_wav2lip",
                "label": "FOMM + Wav2Lip",
                "description": "Default quality path (requires full stack when PIPELINE_MODE=full).",
            },
            {
                "id": "wav2lip_only",
                "label": "Wav2Lip only",
                "description": "Faster; static head + lip sync when weights are installed.",
            },
            {
                "id": "sadtalker",
                "label": "SadTalker",
                "description": "Audio-driven head animation when SadTalker repo is installed.",
            },
        ]
    }


@router.get("/api/config")
def public_config() -> dict:
    """Runtime flags for the UI (optional)."""
    from ..config import INLINE_GENERATION, PIPELINE_MODE, USE_MEMORY_STORE

    cuda = False
    try:
        import torch

        cuda = bool(torch.cuda.is_available())
    except Exception:
        pass
    return {
        "pipeline_mode": PIPELINE_MODE,
        "inline_generation": INLINE_GENERATION,
        "memory_store": USE_MEMORY_STORE,
        "cuda_available": cuda,
    }
