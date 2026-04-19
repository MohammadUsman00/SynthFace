import logging
import shutil
import time
from pathlib import Path

from ..config import OUTPUT_DIR, PIPELINE_MODE
from ..redis_job import set_job, update_progress
from . import bg_remove, emotion_ctrl, fomm_infer, head_pose, sadtalker_infer, video_compose, wav2lip_infer
from .face_detect import analyze_photo, save_face_crop_aligned

logger = logging.getLogger(__name__)


def _tick(job_id: str, stage: str, p: int) -> None:
    update_progress(job_id, stage, min(100, max(0, p)))


def run_generation(job_id: str, payload: dict) -> None:
    photo = Path(payload["photo_path"]).resolve()
    audio = Path(payload["audio_path"]).resolve()
    out_path = OUTPUT_DIR / f"{job_id}_out.mp4"
    work = OUTPUT_DIR / f"work_{job_id}"
    work.mkdir(parents=True, exist_ok=True)

    yaw = float(payload.get("yaw", 0))
    pitch = float(payload.get("pitch", 0))
    roll = float(payload.get("roll", 0))

    custom_bg = None
    if payload.get("custom_bg_path"):
        p = Path(payload["custom_bg_path"]).resolve()
        if p.is_file():
            custom_bg = p

    try:
        if not photo.is_file():
            raise FileNotFoundError(f"missing photo: {photo}")
        if not audio.is_file():
            raise FileNotFoundError(f"missing audio: {audio}")

        # 1) Face / landmark (detect + optional aligned crop path from upload)
        set_job(job_id, status="running", stage="landmark_detect", progress=0)
        _tick(job_id, "landmark_detect", 50)
        face_crop = Path(payload["face_crop_path"]) if payload.get("face_crop_path") else None
        if not face_crop or not face_crop.is_file():
            det = analyze_photo(photo)
            if not det.ok or not det.crop_box:
                raise RuntimeError("face detection failed for pipeline")
            face_crop = work / "auto_face.jpg"
            save_face_crop_aligned(photo, det, face_crop)
        _tick(job_id, "landmark_detect", 100)

        # Emotion metadata (latent hook — real FOMM uses `emo` in full mode)
        emo = emotion_ctrl.summarize_for_metadata(
            str(payload.get("emotion", "neutral")),
            float(payload.get("expression_intensity", 65)),
        )
        logger.info("emotion meta (pre-fomm): %s", emo)

        model = str(payload.get("model", "fomm_wav2lip"))
        bg_mode = str(payload.get("bg_mode", "keep"))

        # Blur BG: operate on full frame so background exists
        if bg_mode == "blur":
            src_for_pose = photo
        else:
            src_for_pose = face_crop

        pose_path = work / "pose.png"
        head_pose.apply_head_pose_path(src_for_pose, pose_path, yaw, pitch, roll)
        working: Path = pose_path

        # SadTalker: optional full-pipeline branch (uses full portrait + audio)
        if model == "sadtalker" and PIPELINE_MODE == "full":
            _tick(job_id, "fomm", 40)
            sv = sadtalker_infer.try_audio_driven_head(photo, audio, work)
            _tick(job_id, "fomm", 100)
            _tick(job_id, "wav2lip", 100)
            if sv and sv.is_file():
                _tick(job_id, "bg_remove", 100)
                _tick(job_id, "compose", 50)
                shutil.copy2(sv, out_path)
                _tick(job_id, "compose", 100)
                set_job(job_id, status="completed", stage="done", progress=100, result_path=str(out_path), message="ok")
                return

        # 2) FOMM (motion / driving)
        _tick(job_id, "fomm", 10)
        time.sleep(0.02)
        fomm_out = None
        if PIPELINE_MODE == "full" and model in ("fomm_wav2lip",):
            fomm_out = fomm_infer.try_generate_motion_video(working, audio, work, emotion_meta=emo)
        _tick(job_id, "fomm", 100)
        if fomm_out and fomm_out.is_file():
            working = fomm_out

        # 3) Wav2Lip (still image or video from FOMM)
        _tick(job_id, "wav2lip", 10)
        wl_out = None
        if PIPELINE_MODE == "full" and model in ("fomm_wav2lip", "wav2lip_only"):
            wl_out = wav2lip_infer.try_lip_sync_video(working, audio, work)
        _tick(job_id, "wav2lip", 100)
        if wl_out and wl_out.is_file():
            working = wl_out

        # 4) emotion: already logged; placeholder for FOMM latent edit on `working`

        # 5) Background (image path; stub does not matte video yet)
        _tick(job_id, "bg_remove", 30)
        if working.suffix.lower() in {".mp4", ".webm", ".mov"}:
            prep = working
        else:
            prep = bg_remove.apply_bg_mode(
                working,
                bg_mode,
                out_dir=work / "bg",
                custom_bg=custom_bg,
            )
        _tick(job_id, "bg_remove", 100)

        # 6) Compose + audio
        _tick(job_id, "compose", 20)
        res = str(payload.get("resolution", "720p"))
        fps = int(payload.get("fps", 25))
        if not video_compose.which_ffmpeg():
            raise RuntimeError("ffmpeg not installed or not in PATH")

        if prep.suffix.lower() in {".mp4", ".webm", ".mov"} and prep.is_file():
            video_compose.mux_video_audio(prep, audio, out_path, fps=fps, resolution=res)
        else:
            video_compose.run_ffmpeg_image_audio(prep, audio, out_path, fps=fps, resolution=res)

        _tick(job_id, "compose", 100)

        set_job(job_id, status="completed", stage="done", progress=100, result_path=str(out_path), message="ok")

    except Exception as e:
        logger.exception("run_generation failed: %s", e)
        set_job(job_id, status="failed", stage="error", progress=0, error=str(e))
