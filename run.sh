#!/usr/bin/env bash
# NetOps Lite AI — Local & Docker Launcher Script (macOS / Linux)
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

DOCKER_MODE=false
SEED_MODE=false
HASH_EMBED=false

for arg in "$@"; do
  case "$arg" in
    --docker) DOCKER_MODE=true ;;
    --seed) SEED_MODE=true ;;
    --hash-embeddings) HASH_EMBED=true ;;
  esac
done

if [ ! -f "$ROOT_DIR/.env" ] && [ -f "$ROOT_DIR/.env.example" ]; then
  cp "$ROOT_DIR/.env.example" "$ROOT_DIR/.env"
  echo "[INFO] Created .env from .env.example"
fi

if [ "$DOCKER_MODE" = true ]; then
  cd "$ROOT_DIR"
  docker compose up --build -d
  if [ "$SEED_MODE" = true ]; then
    docker compose exec backend python -m app.seed
  fi
  echo "[READY] Web UI: http://localhost:3000 | API Docs: http://localhost:8000/api/docs"
  exit 0
fi

if [ ! -d "$BACKEND_DIR/.venv" ]; then
  echo "[INFO] Creating Python virtual environment..."
  cd "$BACKEND_DIR"
  python3 -m venv .venv
  .venv/bin/pip install --upgrade pip
  .venv/bin/pip install --prefer-binary -r requirements.txt
fi

if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
  echo "[INFO] Installing frontend dependencies..."
  cd "$FRONTEND_DIR"
  npm install
fi

if [ "$HASH_EMBED" = true ]; then
  export EMBEDDING_PROVIDER="hash_fallback"
else
  export HF_HUB_DISABLE_XET="1"
fi

if [ "$SEED_MODE" = true ]; then
  echo "[INFO] Seeding database and RAG knowledge base..."
  (cd "$BACKEND_DIR" && .venv/bin/python -m app.seed)
fi

cleanup() {
  echo ""
  echo "[INFO] Stopping NetOps Lite AI servers..."
  kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "[INFO] Starting FastAPI Backend (http://127.0.0.1:8000)..."
(cd "$BACKEND_DIR" && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload) &
BACKEND_PID=$!

echo "[INFO] Starting React Frontend (http://127.0.0.1:5173)..."
(cd "$FRONTEND_DIR" && npm run dev -- --host 127.0.0.1 --port 5173) &
FRONTEND_PID=$!

echo ""
echo "======================================================"
echo "  NetOps Lite AI is running!"
echo "  Frontend UI : http://127.0.0.1:5173"
echo "  Backend API : http://127.0.0.1:8000/api/health"
echo "  OpenAPI Docs: http://127.0.0.1:8000/api/docs"
echo "  Press Ctrl+C to stop both services."
echo "======================================================"

wait
