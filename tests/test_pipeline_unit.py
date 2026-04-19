"""Pure pipeline unit tests (no HTTP)."""

from __future__ import annotations

from pathlib import Path

from backend.pipeline import emotion_ctrl


def test_emotion_vector_scales():
    v = emotion_ctrl.scale_vector(emotion_ctrl.emotion_vector("happy"), 50)
    assert v["mouth"] != 0


def test_bg_mode_keep(tmp_path: Path):
    from backend.pipeline import bg_remove

    img = tmp_path / "a.jpg"
    img.write_bytes(b"\xff\xd8\xff\xe0\x00\x10JFIF" + b"\x00" * 2000)
    out = tmp_path / "w"
    out.mkdir(exist_ok=True)
    r = bg_remove.apply_bg_mode(img, "keep", out_dir=out / "sub", custom_bg=None)
    assert r.is_file()


def test_bg_mode_blur(tmp_path: Path):
    import numpy as np
    import cv2

    from backend.pipeline import bg_remove

    p = tmp_path / "b.jpg"
    arr = np.zeros((64, 64, 3), dtype=np.uint8)
    arr[:] = (40, 80, 120)
    cv2.imwrite(str(p), arr)
    r = bg_remove.apply_bg_mode(p, "blur", out_dir=tmp_path / "w", custom_bg=None)
    assert r.is_file()
