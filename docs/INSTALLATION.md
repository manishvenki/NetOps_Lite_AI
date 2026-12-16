# NetOps Lite AI — Installation & Deployment Guide

## Prerequisites

- **Docker Deployment**: Docker Engine 24+ and Docker Compose v2+
- **Local Development**:
  - Python 3.12+
  - Node.js 20+ and npm 10+
  - MongoDB 7.0+ running locally on `mongodb://localhost:27017`

## 1. Environment Configuration

Copy the environment template and configure strong secrets before running:

```bash
cp .env.example .env
```

Key variables in `.env`:
- `JWT_SECRET_KEY` and `JWT_REFRESH_SECRET_KEY`: Replace with random 32+ character strings.
- `LLM_PROVIDER`: Set to `heuristic` (default, no API key required), `openai`, `gemini`, `anthropic`, or `ollama`.
- `OPENAI_API_KEY` / `GEMINI_API_KEY` / `ANTHROPIC_API_KEY`: Provide only on the backend when using an external LLM provider.
- `EMBEDDING_PROVIDER`: `sentence_transformers` (downloads `all-MiniLM-L6-v2` on first use) or `hash_fallback` (instant offline embeddings).

## 2. Option A — Docker Compose Deployment (Recommended)

Starts MongoDB, ChromaDB, FastAPI Backend, and Nginx Frontend with health checks and persistent volumes:

```bash
docker compose up --build -d
```

Seed initial demo users, incidents, logs, and knowledge documents inside the running backend container:

```bash
docker compose exec backend python -m app.seed
```

Access the application:
- **Web App**: `http://localhost:3000`
- **Backend API**: `http://localhost:8000/api/health`
- **Swagger OpenAPI Docs**: `http://localhost:8000/api/docs`

## 3. Option B — Local Development Setup

### Backend (FastAPI)

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install --prefer-binary -r requirements.txt
python -m app.seed
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### Frontend (React + Vite + Tailwind)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## 4. Seeded Demo Credentials (Development Only)

| Role | Email | Password |
| --- | --- | --- |
| Administrator | `admin@netopslite.ai` | `AdminPassword123!` |
| IT Support Engineer | `marcus.support@netopslite.ai` | `SupportPassword123!` |
| IT Support Engineer | `priya.support@netopslite.ai` | `SupportPassword123!` |
| Employee | `employee@netopslite.ai` | `EmployeePassword123!` |

> Change or remove seeded accounts before any shared or production deployment.

## 5. Running Automated Tests

### Backend Tests (Pytest — Offline, Mocked LLM & Ephemeral ChromaDB)

```bash
cd backend
pytest -v
```

### Frontend Verification (TypeScript, Vitest & Production Build)

```bash
cd frontend
npm run typecheck
npm run test
npm run build
```
