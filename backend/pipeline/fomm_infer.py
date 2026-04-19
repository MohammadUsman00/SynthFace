"""First Order Motion Model — run upstream demo.py when repo, checkpoint, and driving video exist."""

from __future__ import annotations

import logging
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Optional

from ..config import (
    FOMM_CHECKPOINT,
    FOMM_CONFIG,
    FOMM_DRIVING_VIDEO,
    FOMM_REPO,
    PIPELINE_MODE,
)

logger = logging.getLogger(__name__)


def _cuda_ok() -> bool:
    try:
        import torch

        return bool(torch.cuda.is_available())
    except Exception:
        return False


def is_available() -> bool:
    return (
        PIPELINE_MODE == "full"
        and FOMM_REPO.is_dir()
        and (FOMM_REPO / "demo.py").is_file()
        and FOMM_CHECKPOINT.is_file()
        and FOMM_CONFIG.is_file()
    )


def try_generate_motion_video(
    source_image: Path,
    _audio_path: Path,
    work_dir: Path,
    *,
    emotion_meta: dict[str, Any],
) -> Optional[Path]:
    """
    Run FOMM demo.py: source image + driving video -> result MP4.
    Requires SYNTHFACE_FOMM_DRIVING_VIDEO pointing to a driving clip (MP4).
    `emotion_meta` is reserved for future latent hooks; upstream demo does not use it yet.
    """
    _ = emotion_meta
    _ = _audio_path
    if not is_available():
        return None
    if FOMM_DRIVING_VIDEO is None or not FOMM_DRIVING_VIDEO.is_file():
        logger.info(
            "FOMM skipped: set SYNTHFACE_FOMM_DRIVING_VIDEO to a driving MP4 (see first-order-model README)."
        )
        return None

    source_image = source_image.resolve()
    work_dir.mkdir(parents=True, exist_ok=True)
    out_path = work_dir / "fomm_out.mp4"

    cmd = [
        sys.executable,
        "demo.py",
        "--config",
        str(FOMM_CONFIG.resolve()),
        "--checkpoint",
        str(FOMM_CHECKPOINT.resolve()),
        "--source_image",
        str(source_image),
        "--driving_video",
        str(FOMM_DRIVING_VIDEO.resolve()),
        "--result_video",
        str(out_path.resolve()),
        "--relative",
        "--adapt_scale",
    ]
    if not _cuda_ok():
        cmd.append("--cpu")

    env = os.environ.copy()
    env.setdefault("PYTHONIOENCODING", "utf-8")

    logger.info("FOMM: %s", " ".join(cmd))
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(FOMM_REPO.resolve()),
            env=env,
            capture_output=True,
            text=True,
            timeout=int(os.environ.get("SYNTHFACE_FOMM_TIMEOUT_SEC", "7200")),
        )
    except subprocess.TimeoutExpired as e:
        raise RuntimeError("FOMM inference timed out") from e

    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip()
        logger.error("FOMM failed (%s): %s", proc.returncode, err[-4000:])
        raise RuntimeError(f"FOMM inference failed (exit {proc.returncode}): {err[-2000:]}")

    if not out_path.is_file():
        raise RuntimeError(f"FOMM did not write expected file: {out_path}")

    return out_path
