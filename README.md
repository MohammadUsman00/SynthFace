# SynthFace

**Local-first talking-head video studio** — upload a portrait and an audio clip, run a configurable CV/ML pipeline on your own machine, and export video without sending media to third-party inference APIs.

---

## Table of contents

1. [What this project is](#what-this-project-is)
2. [What it does](#what-it-does)
3. [Why it matters](#why-it-matters)
4. [Architecture](#architecture)
5. [Prerequisites](#prerequisites)
6. [Quick start](#quick-start)
7. [Docker](#docker)
8. [Pipeline modes](#pipeline-modes)
9. [Configuration](#configuration)
10. [HTTP API](#http-api)
11. [Development & tests](#development--tests)
12. [Repository layout](#repository-layout)
13. [Third-party models & licensing](#third-party-models--licensing)

---

## What this project is

SynthFace is a **full-stack application** for experimenting with **audio-driven talking head** generation:

- **Frontend** — React 18, Vite 5, TypeScript, Tailwind CSS. A studio UI for photo/audio upload, controls (emotion, head pose, background, model choice), progress, preview, and export.
- **Backend** — FastAPI service for uploads, job orchestration, WebSocket progress, optional **Celery + Redis** for queued work, and a **Python pipeline** (face mesh, optional motion and lip-sync models, FFmpeg composition).

The design goal is **100% local execution**: your files stay on hardware you control, and you are not billed per minute by a hosted “avatar” API.

---

## What it does

| Capability | Description |
|------------|-------------|
| **Portrait ingest** | Accepts common image formats; runs **MediaPipe Face Mesh** for landmarks; optional dense mesh for visualization; aligned face crop when detection succeeds. |
| **Audio ingest** | Accepts common audio formats plus **WebM** from in-browser recording; returns duration and lightweight waveform peaks for the UI. |
| **Generation jobs** | Async jobs with **HTTP polling** and **`/ws/{job_id}`** updates. Routes pin the **model** server-side (`fomm_wav2lip`, `wav2lip_only`, `sadtalker`) to match UI selection. |
| **Background handling** | Modes such as keep, blur, remove (optional **rembg** / U²-Net quality path), and custom image or video. |
| **Export** | Re-encode and download **MP4**, **WebM**, or **GIF** at chosen resolution and frame rate via FFmpeg helpers. |
| **Legacy UI** | Optional **`synthface.html`** served from the same origin as the API for simple demos without the React build. |

**Default runtime path** uses **`SYNTHFACE_PIPELINE_MODE=stub`**: a **still portrait + audio** composite exported as MP4 so the stack is usable end-to-end without cloning large model repos. **Full mode** wires in optional **FOMM**, **Wav2Lip**, and **SadTalker** when repositories and checkpoints are installed (see [Pipeline modes](#pipeline-modes)).

---

## Why it matters

- **Privacy & compliance** — Biometric-adjacent data (faces, voice) often must not leave a jurisdiction or a corporate network. A local pipeline supports stricter data policies than cloud-only avatars.
- **Cost predictability** — No per-request pricing; cost is your hardware, electricity, and engineer time.
- **Research & education** — You can inspect stages (landmarks, job stages, FFmpeg steps), swap components, and compare **stub vs full** behavior without a black-box SaaS.
- **Reproducibility** — Pin Python, PyTorch, and checkpoint versions in your own environment instead of depending on a vendor’s changing API.

SynthFace is **not** a drop-in replacement for a managed commercial API; it is a **transparent, self-hosted foundation** you extend and harden for your use case.

---

## Architecture

```text
┌─────────────────────────────────────────────────────────────┐
│  Browser  ·  React studio (Vite) or synthface.html          │
└───────────────────────────┬─────────────────────────────────┘
                            │  HTTP / WebSocket
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  FastAPI  ·  /api/*  ·  /ws/{job_id}  ·  optional static    │
└───────────────────────────┬─────────────────────────────────┘
                            │
         ┌──────────────────┼──────────────────┐
         ▼                  ▼                  ▼
   Upload + CV      Job store (memory      Pipeline runner
   (MediaPipe,       or Redis) +            (stub or full:
   OpenCV, …)        Celery optional)       FOMM / Wav2Lip / …)
                            │
                            ▼
                    FFmpeg · outputs on disk
```

| Layer | Technologies |
|--------|----------------|
| **UI** | React 18, Vite 5, TypeScript, Tailwind CSS, Framer Motion, Wavesurfer.js, Zustand, Axios |
| **API** | FastAPI (OpenAPI app `0.2.0`), WebSocket `/ws/{job_id}`, optional Celery + Redis |
| **CV / ML** | MediaPipe Face Mesh, OpenCV, Pillow, NumPy; optional **rembg** (U²-Net); optional PyTorch stacks per upstream repo in **full** mode |
| **Video** | FFmpeg (required for practical export in stub and full paths) |

Design token: primary accent **`#534AB7`** (`frontend/tailwind.config.js`).

---

## Prerequisites

- **Python** 3.10 or newer.
- **Node.js** LTS and **npm** (for the React studio).
- **FFmpeg** on `PATH` — required for muxing/encoding in the default stub pipeline and for export helpers.
- **Git** — for cloning optional model repositories.

---

## Quick start

### Backend (API + optional legacy HTML on port 8000)

**Linux / macOS / Git Bash:**

```bash
pip install -r backend/requirements.txt
python run.py
```

Open **http://127.0.0.1:8000/** when `SYNTHFACE_SERVE_STATIC=1` (default): same origin as `/api` (no CORS friction for `synthface.html`).

**Windows (PowerShell)** — use `;` instead of `&&` where needed:

```powershell
cd "C:\path\to\synthface"
pip install -r backend\requirements.txt
python run.py
```

From the repository root, **`npm run dev`** is wired to **`python run.py`** in `package.json` (API only, not the Vite UI).

### React studio (recommended UI)

Second terminal — **Linux / macOS:**

```bash
cd frontend && npm install && npm run dev
```

**Windows (PowerShell):**

```powershell
cd frontend
npm install
npm run dev
```

Open **http://127.0.0.1:5173**. The Vite dev server proxies **`/api`** and **`/ws`** to **http://127.0.0.1:8000** (override with **`VITE_PROXY_TARGET`** if the API runs elsewhere).

From the repo root you can run **`npm run dev:ui`** while the API is already on port 8000.

### Optional: model checkout script

```bash
bash setup.sh
```

On **Windows**, run **`setup.sh`** from **Git Bash** or **WSL**, or repeat its steps manually: virtual environment, `pip install -r backend/requirements.txt`, create `backend/models/`, clone **first-order-model**, **Wav2Lip**, and **SadTalker**, then download checkpoints per each project’s documentation (URLs change over time).

- Optional **background removal** quality: `pip install -r backend/requirements-ml.txt`
- Optional **full deep-learning** stack and ordering: `backend/requirements-ml-full.txt`
- **PyTorch with CUDA** (adjust index URL to your CUDA version), for example:

```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

---

## Docker

```bash
docker compose up --build
```

- **API:** http://localhost:8000  
- **UI:** http://localhost:5173  

Compose now includes a dedicated **`worker`** service for Celery by default.

On **Linux** with NVIDIA Container Toolkit, you can uncomment the GPU **`deploy.resources`** block in `docker-compose.yml`.

---

## Pipeline modes

| Mode | Environment | Behavior |
|------|-------------|----------|
| **Stub** | `SYNTHFACE_PIPELINE_MODE=stub` *(default)* | End-to-end **still image + audio** MP4 via FFmpeg; emotion metadata and background modes (keep / blur / remove / custom) are exercised without requiring FOMM/Wav2Lip weights. |
| **Full** | `SYNTHFACE_PIPELINE_MODE=full` | Attempts **FOMM**, **Wav2Lip**, and **SadTalker** branches when repos and checkpoints are available; implementation details live under `backend/pipeline/` (e.g. `runner.py`, `*_infer.py`). Falls back when dependencies are missing. |

Generation **`model`** field (and dedicated POST routes): **`fomm_wav2lip`**, **`wav2lip_only`**, **`sadtalker`**.

---

## Configuration

| Variable | Role |
|----------|------|
| `SYNTHFACE_PIPELINE_MODE` | `stub` or `full` |
| `SYNTHFACE_USE_MEMORY` | `1` *(default)* — in-process job store + WebSocket polling; `0` — Redis-backed store |
| `SYNTHFACE_INLINE` | `1` *(default)* — pipeline in a background thread; `0` — dispatch Celery tasks |
| `SYNTHFACE_SERVE_STATIC` | `1` *(default)* — serve `synthface.html` at `/`; `0` — API only |
| `SYNTHFACE_CORS_ORIGINS` | Comma-separated allowed browser origins (defaults include Vite and local API hosts) |
| `SYNTHFACE_API_KEY` | Optional API key; when set, clients must send `x-api-key` (WS: `?api_key=...`) |
| `SYNTHFACE_RATE_LIMIT` | `1` *(default)* enables in-process per-IP+route limiting |
| `SYNTHFACE_RATE_LIMIT_WINDOW_SECONDS` | Rate-limit window size in seconds (default `60`) |
| `SYNTHFACE_RATE_LIMIT_MAX_REQUESTS` | Max requests per window per IP+route (default `120`) |
| `SYNTHFACE_ALLOW_EXTERNAL_PATHS` | `0` *(default)* blocks arbitrary local file paths in generation requests |

Additional paths and checkpoints are documented in **`backend/config.py`**. Defaults for local development are also set in **`run.py`**.

---

## HTTP API

| Method | Path |
|--------|------|
| POST | `/api/upload/photo` — form field **`file`**; optional form **`dense=true`** for full mesh XY |
| POST | `/api/upload/audio` |
| POST | `/api/upload/background` |
| POST | `/api/generate` — preferred payload: `photo_id`, `audio_id`, optional `background_id`; legacy `*_path` fields are restricted |
| POST | `/api/generate/fomm-wav2lip` |
| POST | `/api/generate/wav2lip-only` |
| POST | `/api/generate/sadtalker` |
| GET | `/api/models` |
| GET | `/api/job/{id}/status` |
| GET | `/api/result/{id}` |
| WS | `/ws/{id}` |
| POST | `/api/export` |
| GET | `/api/export/download/{id}?format=mp4` — `format` may be **`webm`** or **`gif`** |
| GET | `/api/config` — exposes `pipeline_mode`, `inline_generation`, `memory_store`, `cuda_available` |
| GET | `/api/health` |

---

## Development & tests

Install dev dependencies (includes backend requirements via `requirements-dev.txt`):

```bash
pip install -r requirements-dev.txt
python -m pytest tests -v
```

**Root npm scripts:** `npm test` → pytest; `npm run build:ui` → production build of the frontend into `frontend/dist`.

---

## Repository layout

```text
synthface/
├── frontend/              # React + Vite application
├── backend/
│   ├── main.py            # FastAPI app, WebSocket, static index
│   ├── config.py
│   ├── celery_app.py
│   ├── routers/           # upload, generate, export
│   ├── pipeline/          # detection, inference hooks, compose
│   ├── models/            # optional cloned repos + weights (see setup.sh)
│   └── requirements*.txt
├── synthface.html         # legacy single-page UI (optional)
├── run.py                 # local dev entry (uvicorn)
├── docker-compose.yml
├── Dockerfile.backend
├── setup.sh
├── tests/                 # API smoke + pipeline unit tests
└── package.json           # root scripts (dev, test, build:ui)
```

---

## Third-party models & licensing

When you enable **full** inference, you may use checkpoints and code from **first-order-model (FOMM)**, **Wav2Lip**, **SadTalker**, and optional **rembg** / U²-Net. Each upstream project carries its own **license and attribution** requirements. **SynthFace does not redistribute those weights**; you must download them legally and comply with each license before shipping or publishing derivative work.

---

SynthFace is intended for **responsible use**: obtain consent for likeness and voice, respect copyright on inputs and outputs, and follow applicable law in your jurisdiction.
