from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np

try:
    import mediapipe as mp

    _mp_face = mp.solutions.face_mesh
except Exception:  # pragma: no cover
    _mp_face = None


@dataclass
class FaceDetectResult:
    ok: bool
    face_count: int
    width: int
    height: int
    landmarks: list[dict[str, float]]  # normalized x,y,z
    crop_box: tuple[int, int, int, int] | None  # x,y,w,h in pixels
    error: str | None = None


def _fallback_landmarks_from_box(
    x: int,
    y: int,
    fw: int,
    fh: int,
    img_w: int,
    img_h: int,
) -> list[dict[str, float]]:
    # Coarse synthetic points so the UI can still visualize a face region
    # when MediaPipe is unavailable on this Python/platform combo.
    px = [0.12, 0.5, 0.88, 0.28, 0.72, 0.5, 0.34, 0.66]
    py = [0.18, 0.1, 0.18, 0.42, 0.42, 0.6, 0.8, 0.8]
    out: list[dict[str, float]] = []
    for rx, ry in zip(px, py):
        ax = float(x + fw * rx) / float(max(1, img_w))
        ay = float(y + fh * ry) / float(max(1, img_h))
        out.append({"x": max(0.0, min(1.0, ax)), "y": max(0.0, min(1.0, ay)), "z": 0.0})
    return out


def _detect_face_fallback(image_bgr: np.ndarray) -> FaceDetectResult:
    h, w = image_bgr.shape[:2]
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    detector = cv2.CascadeClassifier(cascade_path)
    if detector.empty():
        return FaceDetectResult(False, 0, w, h, [], None, "mediapipe not available and haarcascade load failed")

    faces = detector.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(64, 64))
    if len(faces) == 0:
        return FaceDetectResult(False, 0, w, h, [], None, "no face detected (opencv fallback)")
    if len(faces) != 1:
        return FaceDetectResult(False, int(len(faces)), w, h, [], None, f"expected 1 face, found {len(faces)}")

    x, y, fw, fh = [int(v) for v in faces[0]]
    crop_box = (x, y, max(1, fw), max(1, fh))
    pts = _fallback_landmarks_from_box(x, y, fw, fh, w, h)
    return FaceDetectResult(True, 1, w, h, pts, crop_box, "mediapipe not available (opencv fallback)")


def detect_face_mesh(image_bgr: np.ndarray) -> FaceDetectResult:
    if image_bgr is None or image_bgr.size == 0:
        return FaceDetectResult(False, 0, 0, 0, [], None, "empty image")
    h, w = image_bgr.shape[:2]
    if _mp_face is None:
        return _detect_face_fallback(image_bgr)

    rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    opts: dict = dict(static_image_mode=True, max_num_faces=4, min_detection_confidence=0.5)
    try:
        m = _mp_face.FaceMesh(refine_landmarks=True, **opts)
    except TypeError:
        m = _mp_face.FaceMesh(**opts)
    with m as mesh:
        res = mesh.process(rgb)
        if not res.multi_face_landmarks:
            return FaceDetectResult(False, 0, w, h, [], None, "no face detected")
        n = len(res.multi_face_landmarks)
        if n != 1:
            return FaceDetectResult(False, n, w, h, [], None, f"expected 1 face, found {n}")

        lm = res.multi_face_landmarks[0]
        pts = []
        xs, ys = [], []
        for p in lm.landmark:
            xs.append(p.x * w)
            ys.append(p.y * h)
            pts.append({"x": float(p.x), "y": float(p.y), "z": float(p.z)})

        min_x, max_x = int(max(0, min(xs) - 0.05 * w)), int(min(w, max(xs) + 0.05 * w))
        min_y, max_y = int(max(0, min(ys) - 0.08 * h)), int(min(h, max(ys) + 0.08 * h))
        cw, ch = max_x - min_x, max_y - min_y
        crop_box = (min_x, min_y, cw, ch)

        return FaceDetectResult(True, 1, w, h, pts, crop_box, None)


def analyze_photo(path: Path) -> FaceDetectResult:
    img = cv2.imread(str(path))
    if img is None:
        return FaceDetectResult(False, 0, 0, 0, [], None, "could not read image")
    return detect_face_mesh(img)


def landmarks_for_json(result: FaceDetectResult) -> list[dict[str, Any]]:
    # Preview mesh (~80 points)
    out = []
    step = max(1, len(result.landmarks) // 80)
    for i in range(0, len(result.landmarks), step):
        p = result.landmarks[i]
        out.append({"x": p["x"], "y": p["y"]})
    return out


def landmarks_full_xy(result: FaceDetectResult) -> list[dict[str, float]]:
    """All MediaPipe Face Mesh points (up to 478 with refine)."""
    return [{"x": p["x"], "y": p["y"]} for p in result.landmarks]


def expand_box_with_padding(
    box: tuple[int, int, int, int],
    img_w: int,
    img_h: int,
    padding_frac: float = 0.12,
) -> tuple[int, int, int, int]:
    x, y, cw, ch = box
    pad_x = int(cw * padding_frac)
    pad_y = int(ch * padding_frac)
    nx = max(0, x - pad_x)
    ny = max(0, y - pad_y)
    nw = min(img_w - nx, cw + 2 * pad_x)
    nh = min(img_h - ny, ch + 2 * pad_y)
    return (nx, ny, max(1, nw), max(1, nh))


def crop_bgr_to_box(image_bgr: np.ndarray, box: tuple[int, int, int, int]) -> np.ndarray:
    x, y, w, h = box
    return image_bgr[y : y + h, x : x + w].copy()


def save_face_crop_aligned(src_path: Path, result: FaceDetectResult, dst_path: Path) -> Path:
    """Crop face region with padding for model input / preview."""
    img = cv2.imread(str(src_path))
    if img is None or not result.crop_box:
        raise ValueError("bad image or missing crop_box")
    hh, ww = img.shape[:2]
    box = expand_box_with_padding(result.crop_box, ww, hh, padding_frac=0.12)
    crop = crop_bgr_to_box(img, box)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(dst_path), crop)
    return dst_path
