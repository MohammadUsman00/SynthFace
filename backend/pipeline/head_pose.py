"""Approximate head pose pre-warp (stub) — small-angle affine before FOMM/Wav2Lip."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np


def apply_head_pose(
    image_bgr: np.ndarray,
    yaw_deg: float,
    pitch_deg: float,
    roll_deg: float,
) -> np.ndarray:
    """
    Apply roll + damped translational/shear cues for yaw & pitch (2D proxy).
    Full 3D keypoint warping belongs in FOMM when PIPELINE_MODE=full.
    """
    if image_bgr is None or image_bgr.size == 0:
        return image_bgr
    h, w = image_bgr.shape[:2]
    cx, cy = w / 2, h / 2
    m = cv2.getRotationMatrix2D((cx, cy), float(roll_deg), 1.0)
    # Weak coupling: yaw/pitch shift + mild shear (degrees → small deltas)
    yaw = float(yaw_deg) * 0.35
    pitch = float(pitch_deg) * 0.35
    m[0, 2] += yaw
    m[1, 2] -= pitch
    m[0, 1] += np.tan(np.deg2rad(pitch_deg) * 0.08)
    m[1, 0] += np.tan(np.deg2rad(yaw_deg) * 0.08)
    return cv2.warpAffine(image_bgr, m, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT101)


def apply_head_pose_path(path_in: Path, path_out: Path, yaw: float, pitch: float, roll: float) -> None:
    img = cv2.imread(str(path_in))
    if img is None:
        raise ValueError(f"cannot read {path_in}")
    out = apply_head_pose(img, yaw, pitch, roll)
    path_out.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path_out), out)
