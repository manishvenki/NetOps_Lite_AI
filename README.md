# NetOps Lite AI

**AI-Powered IT Operations & Incident Intelligence Platform**

NetOps Lite AI is a full-stack enterprise IT operations platform built to help IT support teams manage technical incidents, parse and analyze application/system logs with Isolation Forest anomaly detection, search internal troubleshooting knowledge via a role-aware RAG pipeline, generate evidence-based root cause analyses, query an operational AI Copilot, monitor live operational analytics, and export post-incident PDF reports.

> **Strict Project Scope**: NetOps Lite AI focuses exclusively on IT incident management, log intelligence, AI-assisted troubleshooting, knowledge management, and operational analytics. It intentionally excludes network device discovery, LAN subnet scanning, IP/MAC inventory, SNMP/ICMP polling, Zabbix connectors, and network topology visualization.

---

## Key Capabilities

| Module | Implementation Highlights |
| --- | --- |
| **Authentication & RBAC** | `bcrypt` password hashing, JWT access + refresh tokens with logout revocation (`jti`), backend-enforced roles (`Administrator`, `IT Support Engineer`, `Employee`), and full `audit_logs` trail. |
| **IT Incident Management** | End-to-end ticket lifecycle (`Open` → `Assigned` → `In Progress` → `Pending` → `Resolved` → `Closed`), auto-generated `INC-YYYY-XXXX` references, dynamic SLA tracking, public comments vs. staff-only internal notes, validated file attachments, activity timelines, search, filtering, and pagination. |
| **AI Incident Intelligence** | Provider-independent LLM abstraction (OpenAI, Gemini, Anthropic, Ollama, and deterministic `heuristic` fallback), Pydantic-validated classification, priority/severity/team recommendations, TF-IDF cosine duplicate ticket detection, and an explicit **Human Review Gate** (AI never silently mutates tickets). |
| **AI Log Intelligence & ML Engine** | Deterministic parser for `.log`, `.txt`, and `.csv` files (timestamp/severity extraction, grouped & repeated errors, stack traces), automatic secret/token redaction before AI summarization, and a dedicated **Scikit-learn Isolation Forest + Pandas** anomaly detection service with benchmark dataset evaluation (`precision`, `recall`, `F1`, `accuracy`). |
| **Evidence-Based Root Cause Analysis** | Correlates ticket descriptions, error payloads, linked log analyses, historical tickets, and RBAC-filtered knowledge documents; strictly separates **observed evidence** from **AI-inferred hypotheses**, displays uncertainty notices, and never claims an incident is resolved without confirmation. |
| **RAG Knowledge Assistant** | Upload `.pdf` and `.txt` troubleshooting runbooks → text extraction → LangChain `RecursiveCharacterTextSplitter` → Sentence-Transformers embeddings (`all-MiniLM-L6-v2` with offline hash fallback) → **ChromaDB** vector store + MongoDB metadata → role-restricted semantic retrieval with source citations and insufficient-evidence guardrails. |
| **IT Operations Copilot** | Conversational assistant executing controlled, RBAC-scoped read-only operational tools (`lookup_incident`, `get_monthly_incident_stats`, `get_sla_breached_incidents`, `get_unresolved_summary`, `find_similar_resolved_tickets`, `search_knowledge_base`) with destructive-command blocking. |
| **Analytics & PDF Reporting** | Live MongoDB aggregation pipelines for KPIs, SLA compliance, MTTR, category/priority distributions, monthly trends, recurring hotspots, and engineer workload, plus structured incident reports with one-click **ReportLab PDF export**. |

---

## Technology Stack

- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS (Red Enterprise Theme `#090909` / `#181818` / `#E11D48`), React Router, TanStack Query, Axios, Recharts, Lucide React, Framer Motion
- **Backend**: Python 3.12, FastAPI, Pydantic v2, Motor (async MongoDB), PyJWT, bcrypt, ReportLab
- **Database & Vector Store**: MongoDB 7.0 (10 indexed collections) + ChromaDB 1.0+
- **AI & ML**: LangChain, Sentence-Transformers, Scikit-learn (Isolation Forest + TF-IDF), Pandas, PyPDF
- **Infrastructure**: Docker, Docker Compose (persistent volumes, health checks, non-root containers, internal bridge network)

---

## Quick Start

### 1. Configure Environment

```bash
cp .env.example .env
```

Update `JWT_SECRET_KEY` and `JWT_REFRESH_SECRET_KEY`. To enable an external LLM provider, set `LLM_PROVIDER` (`openai`, `gemini`, `anthropic`, or `ollama`) and its matching API key in `.env`. By default, `LLM_PROVIDER=heuristic` runs safely with deterministic structured analysis and zero external API charges.

### 2. One-Command Launcher (Recommended for Local Dev)

```powershell
# Windows (PowerShell or double-click run.bat)
.\run.ps1                  # Start backend (8000) + frontend (5173)
.\run.ps1 -Seed            # Seed demo users, incidents, logs & KB docs, then start
.\run.ps1 -Docker          # Build and run the full Docker Compose stack
```

```bash
# macOS / Linux
chmod +x run.sh
./run.sh --seed
```

### 3. Run with Docker Compose

```bash
docker compose up --build -d
docker compose exec backend python -m app.seed
```

- Web UI: `http://localhost:3000`
- Backend API & OpenAPI Docs: `http://localhost:8000/api/docs`

### 4. Run Locally (Manual Setup)

```bash
# Terminal 1 — Backend
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1   # or: source .venv/bin/activate
pip install --prefer-binary -r requirements.txt
python -m app.seed
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# Terminal 2 — Frontend
cd frontend
npm install
npm run dev
```

Seeded local development credentials are listed in [docs/INSTALLATION.md](docs/INSTALLATION.md).

---

## Testing & Verification

```bash
# Backend pytest suite (offline, mocked LLM providers, ephemeral ChromaDB, mongomock)
cd backend
pytest -v

# Frontend TypeScript check, Vitest component/form tests, and Vite production build
cd frontend
npm run typecheck
npm run test
npm run build
```

---

## Screenshots

| Login & RBAC Workspace | Operations Overview Dashboard |
| :---: | :---: |
| ![Login](docs/screenshots/01_login.png) | ![Dashboard](docs/screenshots/02_dashboard.png) |

| AI Incident Triage & Evidence-Based RCA | Log Intelligence & Isolation Forest ML |
| :---: | :---: |
| ![AI Incident Analysis](docs/screenshots/04_ai_analysis.png) | ![Log Intelligence](docs/screenshots/05_log_intelligence.png) |

| Operational Incident Analytics | AI Incident Reports & PDF Export |
| :---: | :---: |
| ![Analytics](docs/screenshots/08_analytics.png) | ![Reports](docs/screenshots/09_reports.png) |

Additional screenshots (`03_incidents.png`, `06_knowledge_base.png`, `07_copilot.png`) are available in `docs/screenshots/`.

---

## Documentation

- [System Architecture](docs/ARCHITECTURE.md)
- [Database Schema & Indexes](docs/DATABASE.md)
- [REST API Reference](docs/API.md)
- [AI, ML & RAG Workflows](docs/AI_RAG_WORKFLOW.md)
- [Installation & Deployment Guide](docs/INSTALLATION.md)
- [Troubleshooting & Known Limitations](docs/TROUBLESHOOTING.md)
