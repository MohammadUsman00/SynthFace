import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
# Repo root (parent of backend/) — static UI, models, etc.
PROJECT_ROOT = Path(os.environ.get("SYNTHFACE_PROJECT_ROOT", BASE_DIR.parent))

UPLOAD_DIR = Path(os.environ.get("SYNTHFACE_UPLOAD_DIR", BASE_DIR / "data" / "uploads"))
OUTPUT_DIR = Path(os.environ.get("SYNTHFACE_OUTPUT_DIR", BASE_DIR / "data" / "outputs"))
MODELS_DIR = Path(os.environ.get("SYNTHFACE_MODELS_DIR", BASE_DIR / "models"))

REDIS_URL = os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/0")
CELERY_BROKER = os.environ.get("CELERY_BROKER_URL", REDIS_URL)
CELERY_BACKEND = os.environ.get("CELERY_RESULT_BACKEND", REDIS_URL)

# stub | full — full attempts external repos + weights; always falls back to stub if unavailable
PIPELINE_MODE = os.environ.get("SYNTHFACE_PIPELINE_MODE", "stub")

# Run pipeline in a background thread (no Celery). Default on for zero-config local dev.
INLINE_GENERATION = os.environ.get("SYNTHFACE_INLINE", "1") == "1"

# In-process job store + WS polling (no Redis). Default on for zero-config local dev.
USE_MEMORY_STORE = os.environ.get("SYNTHFACE_USE_MEMORY", "1") == "1"

# Serve synthface.html from PROJECT_ROOT when True (same origin as API)
SERVE_STATIC = os.environ.get("SYNTHFACE_SERVE_STATIC", "1") == "1"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
MODELS_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_PHOTO = {".jpg", ".jpeg", ".jfif", ".png", ".webp"}
ALLOWED_AUDIO = {".mp3", ".wav", ".ogg", ".m4a", ".flac", ".webm"}
ALLOWED_BG = {".jpg", ".jpeg", ".png", ".webp", ".mp4", ".webm", ".mov"}

MAX_PHOTO_BYTES = 10 * 1024 * 1024
MAX_AUDIO_BYTES = 50 * 1024 * 1024
MAX_BG_BYTES = 80 * 1024 * 1024

CORS_ORIGINS = os.environ.get(
    "SYNTHFACE_CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000,null",
).split(
    ","
)  # Vite dev server + FastAPI static

# Security controls (safe defaults for local dev)
API_KEY = os.environ.get("SYNTHFACE_API_KEY", "").strip()
RATE_LIMIT_ENABLED = os.environ.get("SYNTHFACE_RATE_LIMIT", "1") == "1"
RATE_LIMIT_WINDOW_SECONDS = int(os.environ.get("SYNTHFACE_RATE_LIMIT_WINDOW_SECONDS", "60"))
RATE_LIMIT_MAX_REQUESTS = int(os.environ.get("SYNTHFACE_RATE_LIMIT_MAX_REQUESTS", "120"))

# Legacy compatibility switch. Keep disabled for safer deployments.
ALLOW_EXTERNAL_PATHS = os.environ.get("SYNTHFACE_ALLOW_EXTERNAL_PATHS", "0") == "1"

# External repo paths (optional; setup.sh clones into models/)
FOMM_REPO = Path(os.environ.get("SYNTHFACE_FOMM_REPO", MODELS_DIR / "first-order-model"))
WAV2LIP_REPO = Path(os.environ.get("SYNTHFACE_WAV2LIP_REPO", MODELS_DIR / "Wav2Lip"))
SADTALKER_REPO = Path(os.environ.get("SYNTHFACE_SADTALKER_REPO", MODELS_DIR / "SadTalker"))

FOMM_CHECKPOINT = Path(os.environ.get("SYNTHFACE_FOMM_CHECKPOINT", MODELS_DIR / "vox-cpk.pth.tar"))
WAV2LIP_CHECKPOINT = Path(os.environ.get("SYNTHFACE_WAV2LIP_CHECKPOINT", MODELS_DIR / "wav2lip_gan.pth"))

# FOMM demo.py needs a driving video (VoxCeleb-style talking clip). Optional.
_fomm_drive = os.environ.get("SYNTHFACE_FOMM_DRIVING_VIDEO", "").strip()
FOMM_DRIVING_VIDEO: Path | None = Path(_fomm_drive) if _fomm_drive else None

FOMM_CONFIG = Path(
    os.environ.get(
        "SYNTHFACE_FOMM_CONFIG",
        str(MODELS_DIR / "first-order-model" / "config" / "vox-256.yaml"),
    )
)

# SadTalker checkpoints directory (see OpenTalker/SadTalker README / download scripts).
SADTALKER_CHECKPOINT_DIR = Path(
    os.environ.get("SYNTHFACE_SADTALKER_CHECKPOINT_DIR", str(MODELS_DIR / "SadTalker" / "checkpoints"))
)
