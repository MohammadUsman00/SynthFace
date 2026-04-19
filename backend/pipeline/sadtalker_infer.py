"""SadTalker — run upstream inference.py when repo + checkpoints exist."""

from __future__ import annotations

import logging
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

from ..config import PIPELINE_MODE, SADTALKER_CHECKPOINT_DIR, SADTALKER_REPO

logger = logging.getLogger(__name__)


def is_available() -> bool:
    if PIPELINE_MODE != "full" or not SADTALKER_REPO.is_dir():
        return False
    if not (SADTALKER_REPO / "inference.py").is_file():
        return False
    # Require at least one weight file under checkpoints (safetensors or pth)
    if not SADTALKER_CHECKPOINT_DIR.is_dir():
        return False
    found = any(SADTALKER_CHECKPOINT_DIR.rglob("*.safetensors")) or any(SADTALKER_CHECKPOINT_DIR.rglob("*.pth"))
    return bool(found)


def _find_latest_mp4(directory: Path) -> Optional[Path]:
    if not directory.is_dir():
        return None
    mp4s = [p for p in directory.glob("*.mp4") if p.is_file()]
    if not mp4s:
        mp4s = [p for p in directory.rglob("*.mp4") if p.is_file()]
    if not mp4s:
        return None
    return max(mp4s, key=lambda p: p.stat().st_mtime)


def try_audio_driven_head(
    image: Path,
    audio_path: Path,
    work_dir: Path,
) -> Optional[Path]:
    """
    Run SadTalker inference.py. Output is discovered under result_dir (timestamped mp4).
    """
    if not is_available():
        return None

    image = image.resolve()
    audio_path = audio_path.resolve()
    work_dir.mkdir(parents=True, exist_ok=True)
    result_dir = work_dir / "sadtalker_results"
    result_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable,
        "inference.py",
        "--driven_audio",
        str(audio_path),
        "--source_image",
        str(image),
        "--result_dir",
        str(result_dir.resolve()),
        "--checkpoint_dir",
        str(SADTALKER_CHECKPOINT_DIR.resolve()),
        "--preprocess",
        "crop",
        "--still",
    ]

    env = os.environ.copy()
    env.setdefault("PYTHONIOENCODING", "utf-8")

    logger.info("SadTalker: %s", " ".join(cmd))
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(SADTALKER_REPO.resolve()),
            env=env,
            capture_output=True,
            text=True,
            timeout=int(os.environ.get("SYNTHFACE_SADTALKER_TIMEOUT_SEC", "10800")),
        )
    except subprocess.TimeoutExpired as e:
        raise RuntimeError("SadTalker inference timed out") from e

    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip()
        logger.error("SadTalker failed (%s): %s", proc.returncode, err[-4000:])
        raise RuntimeError(f"SadTalker inference failed (exit {proc.returncode}): {err[-2000:]}")

    out = _find_latest_mp4(result_dir)
    if not out or not out.is_file():
        raise RuntimeError("SadTalker finished but no MP4 was found under result_dir")

    return out
