import uuid
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from ..config import ALLOWED_AUDIO, ALLOWED_BG, ALLOWED_PHOTO, MAX_AUDIO_BYTES, MAX_BG_BYTES, MAX_PHOTO_BYTES, UPLOAD_DIR
from ..pipeline.face_detect import analyze_photo, landmarks_for_json, landmarks_full_xy, save_face_crop_aligned

router = APIRouter(prefix="/api/upload", tags=["upload"])


@router.post("/photo")
async def upload_photo(
    file: UploadFile = File(...),
    dense: bool = Form(False),
) -> dict:
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_PHOTO:
        raise HTTPException(400, detail=f"unsupported image type: {ext}")

    data = await file.read()
    if len(data) > MAX_PHOTO_BYTES:
        raise HTTPException(400, detail="file too large")

    uid = uuid.uuid4().hex
    path = UPLOAD_DIR / f"{uid}{ext}"
    path.write_bytes(data)

    result = analyze_photo(path)
    if not result.ok:
        path.unlink(missing_ok=True)
        raise HTTPException(400, detail=result.error or "face detection failed")

    if min(result.width, result.height) < 256:
        path.unlink(missing_ok=True)
        raise HTTPException(400, detail="image must be at least 256x256")

    face_crop_path = UPLOAD_DIR / f"{uid}_face.jpg"
    try:
        save_face_crop_aligned(path, result, face_crop_path)
        crop_ok = True
    except Exception:
        crop_ok = False

    out: dict = {
        "file_id": uid,
        "path": str(path),
        "width": result.width,
        "height": result.height,
        "landmarks": landmarks_for_json(result),
        "crop_box": list(result.crop_box) if result.crop_box else None,
        "face_count": result.face_count,
        "landmark_count": len(result.landmarks),
        "face_crop_path": str(face_crop_path) if crop_ok else None,
    }
    if dense:
        out["landmarks_full"] = landmarks_full_xy(result)
    return out


@router.post("/audio")
async def upload_audio(file: UploadFile = File(...)) -> dict:
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_AUDIO:
        raise HTTPException(400, detail=f"unsupported audio type: {ext}")

    data = await file.read()
    if len(data) > MAX_AUDIO_BYTES:
        raise HTTPException(400, detail="file too large")

    uid = uuid.uuid4().hex
    path = UPLOAD_DIR / f"{uid}{ext}"
    path.write_bytes(data)

    duration_sec = 0.0
    waveform_peaks: list[float] = []
    if ext == ".wav":
        import array
        import wave

        try:
            with wave.open(str(path), "rb") as wf:
                frames = wf.getnframes()
                rate = wf.getframerate() or 44100
                duration_sec = frames / float(rate)
                raw = wf.readframes(frames)
                width = wf.getsampwidth()
                if width == 2:
                    samples = array.array("h")
                    samples.frombytes(raw)
                    seq = list(samples)
                else:
                    seq = list(raw)

                n = min(120, max(20, len(seq) // 200))
                hop = max(1, len(seq) // n)
                for i in range(n):
                    chunk = seq[i * hop : (i + 1) * hop] if hop else seq
                    if not chunk:
                        waveform_peaks.append(0.0)
                        continue
                    if width == 2:
                        m = max(1, max(abs(x) for x in chunk))
                        rms = (sum((x / m) ** 2 for x in chunk) / len(chunk)) ** 0.5
                    else:
                        rms = 0.3
                    waveform_peaks.append(float(min(1.0, rms)))
        except Exception:
            duration_sec = 0.0
            waveform_peaks = []

    # Fallback duration estimate from file size (rough)
    if duration_sec <= 0:
        duration_sec = max(0.5, min(600.0, len(data) / (128_000 * 2)))

    if not waveform_peaks:
        import random

        random.seed(uid)
        waveform_peaks = [random.uniform(0.05, 1.0) for _ in range(80)]

    return {
        "file_id": uid,
        "path": str(path),
        "duration_sec": round(duration_sec, 3),
        "waveform_peaks": waveform_peaks[:200],
    }


@router.post("/background")
async def upload_background(file: UploadFile = File(...)) -> dict:
    """Image or video background for custom BG mode."""
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_BG:
        raise HTTPException(400, detail=f"unsupported background type: {ext}")

    data = await file.read()
    if len(data) > MAX_BG_BYTES:
        raise HTTPException(400, detail="file too large")

    uid = uuid.uuid4().hex
    path = UPLOAD_DIR / f"bg_{uid}{ext}"
    path.write_bytes(data)
    return {"file_id": uid, "path": str(path), "is_video": ext in {".mp4", ".webm", ".mov"}}
