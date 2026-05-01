import threading
import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..config import ALLOWED_AUDIO, ALLOWED_BG, ALLOWED_PHOTO, ALLOW_EXTERNAL_PATHS, INLINE_GENERATION, UPLOAD_DIR
from ..pipeline.runner import run_generation
from ..redis_job import get_job, set_job

router = APIRouter(tags=["generate"])


class GenerateBody(BaseModel):
    # Preferred secure inputs (server-issued IDs from upload endpoints).
    photo_id: str | None = None
    audio_id: str | None = None
    background_id: str | None = None
    # Legacy path fields (kept for compatibility, restricted to upload dir by default).
    photo_path: str | None = None
    audio_path: str | None = None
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


def _is_inside(base: Path, candidate: Path) -> bool:
    try:
        candidate.resolve().relative_to(base.resolve())
        return True
    except Exception:
        return False


def _resolve_upload(file_id: str, allowed_exts: set[str], prefix: str = "") -> Path | None:
    clean = file_id.strip()
    if not clean:
        return None
    for ext in sorted(allowed_exts):
        p = UPLOAD_DIR / f"{prefix}{clean}{ext}"
        if p.is_file():
            return p
    return None


def _validate_paths(body: GenerateBody) -> tuple[Path, Path, Path | None, Path | None]:
    photo = _resolve_upload(body.photo_id, ALLOWED_PHOTO) if body.photo_id else None
    audio = _resolve_upload(body.audio_id, ALLOWED_AUDIO) if body.audio_id else None
    custom_bg = _resolve_upload(body.background_id, ALLOWED_BG, prefix="bg_") if body.background_id else None
    face_crop = (UPLOAD_DIR / f"{body.photo_id}_face.jpg") if body.photo_id else None
    if face_crop and not face_crop.is_file():
        face_crop = None

    if body.photo_path and not photo:
        photo = Path(body.photo_path)
    if body.audio_path and not audio:
        audio = Path(body.audio_path)
    if body.custom_bg_path and not custom_bg:
        custom_bg = Path(body.custom_bg_path)
    if body.face_crop_path:
        face_crop = Path(body.face_crop_path)

    if not photo:
        raise HTTPException(400, detail="photo is required (photo_id or photo_path)")
    if not audio:
        raise HTTPException(400, detail="audio is required (audio_id or audio_path)")

    if not photo.is_file():
        raise HTTPException(400, detail=f"photo not found: {photo}")
    if not audio.is_file():
        raise HTTPException(400, detail=f"audio not found: {audio}")
    if custom_bg and not custom_bg.is_file():
        raise HTTPException(400, detail=f"background file not found: {custom_bg}")
    if face_crop and not face_crop.is_file():
        raise HTTPException(400, detail=f"face_crop_path not found: {face_crop}")

    if not ALLOW_EXTERNAL_PATHS:
        for p in (photo, audio):
            if not _is_inside(UPLOAD_DIR, p):
                raise HTTPException(400, detail="paths must be uploaded assets; use photo_id/audio_id")
        if custom_bg and not _is_inside(UPLOAD_DIR, custom_bg):
            raise HTTPException(400, detail="custom background must be uploaded asset; use background_id")
        if face_crop and not _is_inside(UPLOAD_DIR, face_crop):
            raise HTTPException(400, detail="face crop must be inside upload directory")

    return photo.resolve(), audio.resolve(), face_crop.resolve() if face_crop else None, custom_bg.resolve() if custom_bg else None


def _dispatch_generation(body: GenerateBody) -> dict:
    photo, audio, face_crop, custom_bg = _validate_paths(body)

    job_id = uuid.uuid4().hex
    set_job(
        job_id,
        status="queued",
        stage="queued",
        progress=0,
        message="",
        error="",
        photo_path=str(photo),
        audio_path=str(audio),
        result_path="",
        extra=body.model_dump(),
    )
    payload = {
        "photo_path": str(photo),
        "audio_path": str(audio),
        "face_crop_path": str(face_crop) if face_crop else None,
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
        "custom_bg_path": str(custom_bg) if custom_bg else None,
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
