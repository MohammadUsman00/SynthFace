import logging
import shutil
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)


def which_ffmpeg() -> str | None:
    return shutil.which("ffmpeg")


def run_ffmpeg_image_audio(
    image_path: Path,
    audio_path: Path,
    out_path: Path,
    *,
    fps: int = 25,
    resolution: str = "720p",
) -> None:
    """Produce MP4: still image + audio (stub pipeline output)."""
    ff = which_ffmpeg()
    if not ff:
        raise RuntimeError("ffmpeg not found in PATH")

    w, h = _res_wh(resolution)
    # Scale image to fit, pad black
    vf = (
        f"scale=w={w}:h={h}:force_original_aspect_ratio=decrease,"
        f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black,fps={fps}"
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ff,
        "-y",
        "-loop",
        "1",
        "-i",
        str(image_path),
        "-i",
        str(audio_path),
        "-c:v",
        "libx264",
        "-tune",
        "stillimage",
        "-vf",
        vf,
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-pix_fmt",
        "yuv420p",
        "-shortest",
        str(out_path),
    ]
    logger.info("ffmpeg: %s", " ".join(cmd))
    subprocess.run(cmd, check=True, capture_output=True, text=True)


def mux_video_audio(
    video_path: Path,
    audio_path: Path,
    out_path: Path,
    *,
    fps: int = 25,
    resolution: str = "720p",
) -> None:
    """Replace / mux audio from audio_path onto video_path."""
    ff = which_ffmpeg()
    if not ff:
        raise RuntimeError("ffmpeg not found in PATH")
    w, h = _res_wh(resolution)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ff,
        "-y",
        "-i",
        str(video_path),
        "-i",
        str(audio_path),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "libx264",
        "-vf",
        f"scale={w}:{h}",
        "-r",
        str(fps),
        "-c:a",
        "aac",
        "-shortest",
        "-pix_fmt",
        "yuv420p",
        str(out_path),
    ]
    logger.info("ffmpeg mux: %s", " ".join(cmd))
    subprocess.run(cmd, check=True, capture_output=True, text=True)


def reencode(
    input_path: Path,
    out_path: Path,
    *,
    resolution: str = "720p",
    fps: int = 25,
    fmt: str = "mp4",
) -> None:
    ff = which_ffmpeg()
    if not ff:
        raise RuntimeError("ffmpeg not found in PATH")
    w, h = _res_wh(resolution)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if fmt.lower() == "gif":
        pal = out_path.with_suffix(".pal.png")
        vf = f"fps={fps},scale={w}:{h}:flags=lanczos,split[s0][s1];[s0]palettegen[p];[s1][p]paletteuse"
        cmd = [ff, "-y", "-i", str(input_path), "-vf", vf, str(out_path)]
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        if pal.exists():
            pal.unlink(missing_ok=True)
        return

    if fmt.lower() == "webm":
        cmd = [
            ff,
            "-y",
            "-i",
            str(input_path),
            "-vf",
            f"scale={w}:{h}",
            "-r",
            str(fps),
            "-c:v",
            "libvpx-vp9",
            "-crf",
            "32",
            "-b:v",
            "0",
            "-c:a",
            "libopus",
            str(out_path),
        ]
    else:
        cmd = [
            ff,
            "-y",
            "-i",
            str(input_path),
            "-vf",
            f"scale={w}:{h}",
            "-r",
            str(fps),
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "20",
            "-c:a",
            "aac",
            str(out_path),
        ]
    subprocess.run(cmd, check=True, capture_output=True, text=True)


def _res_wh(resolution: str) -> tuple[int, int]:
    r = resolution.lower().replace("p", "").strip()
    mapping = {"480": (854, 480), "720": (1280, 720), "1080": (1920, 1080)}
    return mapping.get(r, (1280, 720))
