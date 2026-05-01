"""API smoke + core route tests."""

from __future__ import annotations

import io
from pathlib import Path
import pytest


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_config(client):
    r = client.get("/api/config")
    assert r.status_code == 200
    j = r.json()
    assert "pipeline_mode" in j
    assert "memory_store" in j


def test_models(client):
    r = client.get("/api/models")
    assert r.status_code == 200
    assert len(r.json()["models"]) == 3


def test_index_serves_ui(client):
    r = client.get("/")
    assert r.status_code == 200
    body = r.text
    assert "SynthFace" in body or "synthface" in body.lower()


def test_job_unknown(client):
    r = client.get("/api/job/deadbeef/status")
    assert r.status_code == 404


def test_generate_invalid_paths(client):
    r = client.post(
        "/api/generate",
        json={
            "photo_path": "/nonexistent/photo.jpg",
            "audio_path": "/nonexistent/a.wav",
        },
    )
    assert r.status_code == 400


def test_generate_invalid_face_crop(client, tmp_path, monkeypatch):
    from backend.pipeline.face_detect import FaceDetectResult

    monkeypatch.setattr(
        "backend.routers.upload.analyze_photo",
        lambda _p: FaceDetectResult(True, 1, 400, 400, [{"x": 0.5, "y": 0.5, "z": 0}], (0, 0, 120, 120), None),
    )
    ph = tmp_path / "p.jpg"
    ph.write_bytes(b"\xff\xd8" + b"\x00" * 300)
    au = tmp_path / "a.wav"
    _write_min_wav(au)
    rp = client.post("/api/upload/photo", files={"file": ("p.jpg", ph.read_bytes(), "image/jpeg")})
    assert rp.status_code == 200
    ra = client.post("/api/upload/audio", files={"file": ("a.wav", au.read_bytes(), "audio/wav")})
    assert ra.status_code == 200
    r = client.post(
        "/api/generate",
        json={
            "photo_id": rp.json()["file_id"],
            "audio_id": ra.json()["file_id"],
            "face_crop_path": "/no/such/face.jpg",
        },
    )
    assert r.status_code == 400


def test_generate_model_routes_equivalent(client, tmp_path, monkeypatch):
    from backend.pipeline.face_detect import FaceDetectResult

    monkeypatch.setattr(
        "backend.routers.upload.analyze_photo",
        lambda _p: FaceDetectResult(True, 1, 400, 400, [{"x": 0.5, "y": 0.5, "z": 0}], (0, 0, 120, 120), None),
    )
    ph = tmp_path / "p.jpg"
    ph.write_bytes(b"\xff\xd8" + b"\x00" * 300)
    au = tmp_path / "a.wav"
    _write_min_wav(au)
    rp = client.post("/api/upload/photo", files={"file": ("p.jpg", ph.read_bytes(), "image/jpeg")})
    assert rp.status_code == 200
    ra = client.post("/api/upload/audio", files={"file": ("a.wav", au.read_bytes(), "audio/wav")})
    assert ra.status_code == 200
    for url in ("/api/generate/wav2lip-only", "/api/generate/fomm-wav2lip", "/api/generate/sadtalker"):
        r = client.post(url, json={"photo_id": rp.json()["file_id"], "audio_id": ra.json()["file_id"]})
        assert r.status_code == 200, url
        assert "job_id" in r.json()


def test_upload_photo_mock_face(client, monkeypatch, tmp_path):
    from backend.pipeline.face_detect import FaceDetectResult

    def _fake(path: Path) -> FaceDetectResult:
        return FaceDetectResult(
            ok=True,
            face_count=1,
            width=512,
            height=512,
            landmarks=[{"x": 0.5, "y": 0.5, "z": 0.0}],
            crop_box=(10, 10, 200, 200),
            error=None,
        )

    monkeypatch.setattr("backend.routers.upload.analyze_photo", _fake)

    buf = io.BytesIO()
    buf.write(b"\xff\xd8\xff\xe0\x00\x10JFIF")  # minimal jpeg-like header
    buf.write(b"\x00" * 5000)
    buf.seek(0)
    files = {"file": ("t.jpg", buf, "image/jpeg")}
    r = client.post("/api/upload/photo", files=files)
    assert r.status_code == 200
    j = r.json()
    assert "path" in j
    assert j["face_count"] == 1


def test_full_generate_pipeline_mock_ffmpeg(client, monkeypatch, tmp_path):
    def _fake_analyze(path: Path):
        from backend.pipeline.face_detect import FaceDetectResult

        return FaceDetectResult(
            True, 1, 400, 400, [{"x": 0.5, "y": 0.5, "z": 0}], (0, 0, 100, 100), None
        )

    monkeypatch.setattr("backend.routers.upload.analyze_photo", _fake_analyze)
    # Runner also calls analyze_photo when upload did not persist a face crop (e.g. cv2 save failed).
    monkeypatch.setattr("backend.pipeline.runner.analyze_photo", _fake_analyze)

    def _fake_save_crop(photo, det, dst: Path) -> Path:
        import cv2
        import numpy as np

        dst.parent.mkdir(parents=True, exist_ok=True)
        img = np.zeros((128, 128, 3), dtype=np.uint8)
        img[:] = (80, 120, 160)
        cv2.imwrite(str(dst), img)
        return dst

    monkeypatch.setattr("backend.pipeline.runner.save_face_crop_aligned", _fake_save_crop)

    ph = tmp_path / "p.jpg"
    ph.write_bytes(b"\xff\xd8" + b"\x00" * 3000)

    def _run(cmd, **kwargs):
        # Last arg is output path from ffmpeg helpers
        outp = Path(cmd[-1])
        outp.parent.mkdir(parents=True, exist_ok=True)
        outp.write_bytes(b"fakevid")

    monkeypatch.setattr("backend.pipeline.video_compose.which_ffmpeg", lambda: "ffmpeg")
    monkeypatch.setattr("subprocess.run", _run)

    au = tmp_path / "a.wav"
    _write_min_wav(au)

    r = client.post("/api/upload/photo", files={"file": ("p.jpg", ph.read_bytes(), "image/jpeg")})
    assert r.status_code == 200
    photo_id = r.json()["file_id"]

    r = client.post("/api/upload/audio", files={"file": ("a.wav", au.read_bytes(), "audio/wav")})
    assert r.status_code == 200
    audio_id = r.json()["file_id"]

    r = client.post(
        "/api/generate",
        json={
            "photo_id": photo_id,
            "audio_id": audio_id,
            "bg_mode": "keep",
            "model": "wav2lip_only",
        },
    )
    assert r.status_code == 200
    job_id = r.json()["job_id"]

    import time

    for _ in range(80):
        st = client.get(f"/api/job/{job_id}/status").json()
        if st["status"] in ("completed", "failed"):
            break
        time.sleep(0.05)
    assert st["status"] == "completed", st

    dl = client.get(f"/api/result/{job_id}")
    assert dl.status_code == 200


def _write_min_wav(path: Path) -> None:
    import struct
    import wave

    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(8000)
        wf.writeframes(b"\x00\x00" * 800)


def test_export_not_found(client):
    r = client.post("/api/export", json={"job_id": "missing_job_id_xyz", "resolution": "720p", "fps": 25, "format": "mp4"})
    assert r.status_code == 404


def test_generate_rejects_external_paths(client, tmp_path):
    ph = tmp_path / "p.jpg"
    ph.write_bytes(b"\xff\xd8" + b"\x00" * 300)
    au = tmp_path / "a.wav"
    _write_min_wav(au)
    r = client.post("/api/generate", json={"photo_path": str(ph), "audio_path": str(au)})
    assert r.status_code == 400

