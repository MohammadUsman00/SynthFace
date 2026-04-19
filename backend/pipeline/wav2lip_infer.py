"""Wav2Lip — run upstream inference.py when repo + weights exist."""

from __future__ import annotations

import logging
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

from ..config import PIPELINE_MODE, WAV2LIP_CHECKPOINT, WAV2LIP_REPO

logger = logging.getLogger(__name__)


def is_available() -> bool:
    return (
        PIPELINE_MODE == "full"
        and WAV2LIP_REPO.is_dir()
        and (WAV2LIP_REPO / "inference.py").is_file()
        and WAV2LIP_CHECKPOINT.is_file()
    )


def try_lip_sync_video(
    face_video_or_image: Path,
    audio_path: Path,
    work_dir: Path,
) -> Optional[Path]:
    """
    Run Wav2Lip inference.py. Accepts a face video or a still image (jpg/png).
    Returns path to output MP4, or None if full mode / deps are not available.
    Raises RuntimeError if inference was attempted but failed.
    """
    if not is_available():
        return None

    face_video_or_image = face_video_or_image.resolve()
    audio_path = audio_path.resolve()
    work_dir.mkdir(parents=True, exist_ok=True)
    out_path = work_dir / "wav2lip_out.mp4"

    cmd = [
        sys.executable,
        "inference.py",
        "--checkpoint_path",
        str(WAV2LIP_CHECKPOINT.resolve()),
        "--face",
        str(face_video_or_image),
        "--audio",
        str(audio_path),
        "--outfile",
        str(out_path.resolve()),
    ]

    env = os.environ.copy()
    # Help face_alignment / torch pick a sensible device
    env.setdefault("PYTHONIOENCODING", "utf-8")

    logger.info("Wav2Lip: %s", " ".join(cmd))
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(WAV2LIP_REPO.resolve()),
            env=env,
            capture_output=True,
            text=True,
            timeout=int(os.environ.get("SYNTHFACE_WAV2LIP_TIMEOUT_SEC", "7200")),
        )
    except subprocess.TimeoutExpired as e:
        raise RuntimeError("Wav2Lip inference timed out") from e

    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip()
        logger.error("Wav2Lip failed (%s): %s", proc.returncode, err[-4000:])
        raise RuntimeError(f"Wav2Lip inference failed (exit {proc.returncode}): {err[-2000:]}")

    if not out_path.is_file():
        raise RuntimeError(f"Wav2Lip did not write expected file: {out_path}")

    return out_path
