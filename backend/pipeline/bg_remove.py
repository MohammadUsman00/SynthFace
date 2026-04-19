"""Background handling: remeg (optional), blur, custom image overlay, or keep."""

from __future__ import annotations

import logging
import shutil
from pathlib import Path

import cv2
import numpy as np

logger = logging.getLogger(__name__)


def _load_bgr(path: Path) -> np.ndarray | None:
    img = cv2.imread(str(path))
    return img


def _save_bgr(path: Path, bgr: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path), bgr)


def blur_background(bgr: np.ndarray, ksize: int = 31) -> np.ndarray:
    k = ksize if ksize % 2 == 1 else ksize + 1
    return cv2.GaussianBlur(bgr, (k, k), 0)


def remove_background_rgba(path: Path, out_png: Path) -> bool:
    """Use rembg if installed; return True on success."""
    try:
        from rembg import remove

        data = path.read_bytes()
        out = remove(data)
        out_png.write_bytes(out)
        return True
    except Exception as e:  # pragma: no cover - optional dep
        logger.warning("rembg unavailable or failed (%s); skipping remove-BG", e)
        return False


def apply_bg_mode(
    photo: Path,
    mode: str,
    *,
    out_dir: Path,
    custom_bg: Path | None = None,
) -> Path:
    """
    Returns path to RGB/BGR image file to feed into the video pipeline (PNG or JPG).
    Modes: remove | blur | custom | keep
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    mode_l = (mode or "keep").lower()
    stem = f"prep_{photo.stem}"

    if mode_l == "keep":
        dest = out_dir / f"{stem}{photo.suffix}"
        shutil.copy2(photo, dest)
        return dest

    bgr = _load_bgr(photo)
    if bgr is None:
        raise ValueError("could not load image for background processing")

    if mode_l == "blur":
        blurred = blur_background(bgr)
        out = out_dir / f"{stem}_blur.jpg"
        _save_bgr(out, blurred)
        return out

    if mode_l == "remove":
        png = out_dir / f"{stem}_norbg.png"
        if remove_background_rgba(photo, png):
            return png
        # Fallback: soft blur + vignette so pipeline still runs
        logger.info("remove-BG fallback: light blur")
        fb = blur_background(bgr, 21)
        out = out_dir / f"{stem}_fb.jpg"
        _save_bgr(out, fb)
        return out

    if mode_l == "custom" and custom_bg and custom_bg.is_file():
        bg_bgr = None
        suf = custom_bg.suffix.lower()
        if suf in {".jpg", ".jpeg", ".png", ".webp"}:
            bg_bgr = _load_bgr(custom_bg)
        elif suf in {".mp4", ".webm", ".mov"}:
            cap = cv2.VideoCapture(str(custom_bg))
            ret, fr = cap.read()
            cap.release()
            if ret:
                bg_bgr = fr
        if bg_bgr is None:
            dest = out_dir / f"{stem}{photo.suffix}"
            shutil.copy2(photo, dest)
            return dest
        h, w = bgr.shape[:2]
        bg_r = cv2.resize(bg_bgr, (w, h))
        # Simple center blend (no seg): soft edge blend
        out = cv2.addWeighted(bgr, 0.72, bg_r, 0.28, 0)
        p = out_dir / f"{stem}_custom.jpg"
        _save_bgr(p, out)
        return p

    dest = out_dir / f"{stem}{photo.suffix}"
    shutil.copy2(photo, dest)
    return dest
