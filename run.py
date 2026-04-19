#!/usr/bin/env python3
"""
Start SynthFace in one process: FastAPI + API + static UI.

Open http://127.0.0.1:8000/ (same origin as /api — no CORS issues).

Usage:
  python run.py

Environment (optional overrides):
  SYNTHFACE_USE_MEMORY=1   # default below
  SYNTHFACE_INLINE=1       # default below — set 0 to use Celery
  SYNTHFACE_SERVE_STATIC=1 # set 0 to API-only
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("SYNTHFACE_PROJECT_ROOT", str(ROOT))
os.environ.setdefault("SYNTHFACE_USE_MEMORY", "1")
os.environ.setdefault("SYNTHFACE_INLINE", "1")
os.environ.setdefault("SYNTHFACE_SERVE_STATIC", "1")

import uvicorn  # noqa: E402

if __name__ == "__main__":
    uvicorn.run(
        "backend.main:app",
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "8000")),
        reload=os.environ.get("UVICORN_RELOAD", "1") == "1",
        reload_dirs=[str(ROOT / "backend")],
    )
