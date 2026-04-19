#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate

pip install -U pip wheel
pip install -r backend/requirements.txt

if command -v npm >/dev/null 2>&1; then
  echo "Installing frontend (optional)..."
  (cd "$ROOT/frontend" && npm install) || true
fi

echo ""
echo "Optional: install PyTorch with CUDA (adjust index URL for your CUDA version):"
echo "  pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118"
echo ""

mkdir -p backend/models backend/data/uploads backend/data/outputs

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "ffmpeg not found — install it for video export (required for stub pipeline)."
fi

MODELS="$ROOT/backend/models"
FOMM="$MODELS/first-order-model"
W2L="$MODELS/Wav2Lip"

if [[ ! -d "$FOMM" ]]; then
  echo "Cloning FOMM into $FOMM ..."
  git clone --depth 1 https://github.com/AliaksandrSiarohin/first-order-model.git "$FOMM" || true
fi
if [[ ! -d "$W2L" ]]; then
  echo "Cloning Wav2Lip into $W2L ..."
  git clone --depth 1 https://github.com/Rudrabha/Wav2Lip.git "$W2L" || true
fi
ST="$MODELS/SadTalker"
if [[ ! -d "$ST" ]]; then
  echo "Cloning SadTalker into $ST ..."
  git clone --depth 1 https://github.com/OpenTalker/SadTalker.git "$ST" || true
fi

echo ""
echo "Download checkpoints into backend/models:"
echo "  - vox-cpk.pth.tar (FOMM — see first-order-model README)"
echo "  - wav2lip_gan.pth (Wav2Lip README)"
echo "Use gdown/wget from each project's instructions (Google Drive links)."
echo "Starting Redis with docker compose (if available)..."
docker compose up -d redis 2>/dev/null || docker-compose up -d redis 2>/dev/null || true

echo ""
echo "Optional Remove-BG quality:"
echo "  pip install -r backend/requirements-ml.txt"
echo ""
echo "Done."
echo "  API + static HTML:  python run.py   → http://127.0.0.1:8000/"
echo "  React studio:       cd frontend && npm run dev   → http://127.0.0.1:5173"
