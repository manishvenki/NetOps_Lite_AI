<div align="center">

# NetOps Lite AI

### **Intelligent IT Operations. Evidence-Based Incident Resolution.**

An enterprise AI-powered IT Operations & Incident Intelligence Platform combining end-to-end ticket lifecycle management, deterministic & Isolation Forest log anomaly detection, role-aware ChromaDB RAG troubleshooting, evidence-based root cause analysis, a read-only IT Operations Copilot, live MongoDB analytics, and ReportLab PDF reporting.

[![React](https://img.shields.io/badge/React-18.3-111111?style=for-the-badge&logo=react&logoColor=E11D48)](https://react.dev)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.6-111111?style=for-the-badge&logo=typescript&logoColor=E11D48)](https://www.typescriptlang.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-111111?style=for-the-badge&logo=fastapi&logoColor=E11D48)](https://fastapi.tiangolo.com)
[![Python](https://img.shields.io/badge/Python-3.12-111111?style=for-the-badge&logo=python&logoColor=E11D48)](https://www.python.org)
[![MongoDB](https://img.shields.io/badge/MongoDB-7.0-111111?style=for-the-badge&logo=mongodb&logoColor=22C55E)](https://www.mongodb.com)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-1.0+-111111?style=for-the-badge&logo=databricks&logoColor=F43F5E)](https://www.trychroma.com)
[![Scikit-learn](https://img.shields.io/badge/Scikit--learn-IsolationForest-111111?style=for-the-badge&logo=scikitlearn&logoColor=F59E0B)](https://scikit-learn.org)
[![Docker](https://img.shields.io/badge/Docker-Compose-111111?style=for-the-badge&logo=docker&logoColor=F8FAFC)](https://www.docker.com)

[![GitHub Repository](https://img.shields.io/badge/GitHub-manishvenki%2FNetOps__Lite__AI-E11D48?style=flat-square&logo=github)](https://github.com/manishvenki/NetOps_Lite_AI)

</div>

---

## Table of Contents

- [1. Project Overview](#1-project-overview)
- [2. Live Application Preview](#2-live-application-preview)
- [3. Screenshot Gallery](#3-screenshot-gallery)
- [4. Core Features](#4-core-features)
- [5. System Architecture](#5-system-architecture)
- [6. AI & Machine Learning Workflows](#6-ai--machine-learning-workflows)
- [7. Technology Stack](#7-technology-stack)
- [8. Project Structure](#8-project-structure)
- [9. Installation & Local Setup](#9-installation--local-setup)
- [10. Environment Variables](#10-environment-variables)
- [11. API Documentation](#11-api-documentation)
- [12. Database Design](#12-database-design)
- [13. Security](#13-security)
- [14. Testing & Verification](#14-testing--verification)
- [15. Troubleshooting](#15-troubleshooting)
- [16. Roadmap](#16-roadmap)
- [17. Contributing](#17-contributing)
- [18. License](#18-license)
- [19. Author & Acknowledgements](#19-author--acknowledgements)

---

## 1. Project Overview

### What NetOps Lite AI Is
**NetOps Lite AI** is a full-stack enterprise IT Operations & Incident Intelligence Platform built for internal IT service desks, application reliability teams, and operations administrators. It unifies structured incident ticketing with deterministic log parsing, unsupervised machine learning anomaly detection, Retrieval-Augmented Generation (RAG) over internal troubleshooting runbooks, and auditable post-incident reporting.

### What Problem It Solves
Traditional helpdesk ticketing systems act as passive forms—engineers manually classify tickets, hunt through noisy multi-megabyte log files, search scattered PDFs for past runbooks, and rewrite incident reports from scratch. NetOps Lite AI reduces triage and diagnosis friction while enforcing enterprise safety guardrails:

- **No silent AI mutations**: AI triage recommendations enter an explicit human review gate (`pending_review`) and only update ticket fields after an authorized engineer reviews and accepts them.
- **Evidence before inference**: Root Cause Analysis strictly separates **observed evidence** (ticket details, error payloads, parsed logs) from **AI-inferred hypotheses**, flags uncertainty when evidence is sparse, and never falsely claims an incident is resolved.
- **Secret-safe AI**: Credentials, Bearer tokens, JWTs, API keys, and database URI passwords are automatically redacted before any context is passed to external LLM providers.
- **Strict scope discipline**: NetOps Lite AI focuses exclusively on IT incident management, log intelligence, AI-assisted troubleshooting, knowledge management, and operational analytics. It intentionally excludes network device discovery, LAN subnet scanning, IP/MAC inventory, SNMP/ICMP polling, Zabbix connectors, and network topology visualization.

### Target Users
- **Administrators**: Manage users, enforce RBAC policies, inspect security audit logs, monitor organization-wide SLA health, and oversee incident escalations.
- **IT Support Engineers**: Triage and resolve incidents, upload and analyze application/system logs, run evidence-based RCA, curate internal runbooks, query the Operations Copilot, and export PDF incident reports.
- **Employees**: Submit IT support tickets, track their own ticket status, upload supporting attachments, post public updates, and search employee-authorized self-service troubleshooting guides.

---

## 2. Live Application Preview

> Captured from the live running application (`React 18 + FastAPI + MongoDB + ChromaDB`, `1440×900` desktop viewport) rendered in the **Red Enterprise Theme** (`#090909` obsidian foundation, `#181818` elevated cards, `#E11D48` crimson accents).

![NetOps Lite AI — Operations Overview Dashboard](docs/screenshots/overview-dashboard.png)

*Operations Overview Dashboard displaying live MongoDB KPI aggregations (total/active/resolved tickets, critical incidents, SLA compliance, mean resolution time, flagged log anomalies), monthly created vs. resolved trends, priority distribution, recent incident queue, and operational insights.*

---

## 3. Screenshot Gallery

### Incident Management & Full Ticket Lifecycle

| Incident Management Queue | Incident Details, Internal Notes & Triage Controls |
| :---: | :---: |
| ![Incident Management](docs/screenshots/incident-management.png) | ![Incident Details](docs/screenshots/incident-details.png) |
| *Searchable, paginated incident table with status, priority, category, and SLA-breach filtering plus one-click AI triage links.* | *Full ticket workspace (`INC-2026-0001`) showing recorded error payload, attachments, public comments vs. staff-only internal notes, triage controls, and chronological activity timeline.* |

### AI Incident Triage, Evidence-Based RCA & Log Intelligence

| AI Incident Triage & Evidence-Based Root Cause Analysis | Log Intelligence, Secret Redaction & Isolation Forest Evaluation |
| :---: | :---: |
| ![AI Incident Analysis](docs/screenshots/ai-incident-analysis.png) | ![Log Intelligence](docs/screenshots/log-intelligence.png) |
| *Side-by-side AI triage classification (`pending_review` human approval gate) and evidence-based RCA separating observed telemetry from unverified AI hypotheses with confidence scoring and confirmation status.* | *Deterministic log parsing of `erp_billing_outage.log` displaying live Isolation Forest benchmark metrics (`Precision 84.6%`, `Recall 100.0%`, `F1 91.7%`), automatic redaction badge (`bearer_token(1), kv_secret(1)`), severity counts, and event timeline.* |

### RAG Knowledge Assistant & IT Operations Copilot

| RAG Knowledge Base with Grounded Citations | IT Operations Copilot with Read-Only Tool Guard |
| :---: | :---: |
| ![Knowledge Base](docs/screenshots/knowledge-base.png) | ![AI Copilot](docs/screenshots/ai-copilot.png) |
| *Semantic ChromaDB retrieval answering `"How do we resolve HTTP 503 QueuePool exhaustion?"` with role-filtered source document citations, relevance scores, and passage excerpts.* | *Conversational assistant answering `"Which incidents have exceeded their SLA?"` using controlled read-only tool calls (`get_sla_breached_incidents`), clickable ticket references, and active destructive-command protection.* |

### Operational Analytics, PDF Reporting & Authentication

| Operational Incident Analytics | AI Incident Report Generator & PDF Export |
| :---: | :---: |
| ![Analytics Dashboard](docs/screenshots/analytics-dashboard.png) | ![Report Generator](docs/screenshots/report-generator.png) |
| *Live MongoDB aggregations across monthly created/resolved/critical trends, category distribution, stacked support engineer workload, and recurring incident hotspots.* | *Structured post-incident report (`RPT-2026-0001`) grounded in real ticket, log, and RCA records—explicitly noting unconfirmed resolution on open tickets—with one-click ReportLab PDF download.* |

<details>
<summary><strong>View Authentication & RBAC Workspace Screenshot</strong></summary>

![Authentication Workspace](docs/screenshots/authentication.png)

*Split-panel Sign In / Create Account interface enforcing JWT authentication, client & server validation, and seeded local development account selectors.*

</details>

---

## 4. Core Features

### Implemented Modules

| Module | Purpose & Organizational Value | Technical Implementation |
| --- | --- | --- |
| **Authentication & RBAC** | Prevents unauthorized access to internal tickets, logs, and restricted runbooks across roles (`Administrator`, `IT Support Engineer`, `Employee`). | `bcrypt` (12 rounds), PyJWT access + refresh tokens, `jti` revocation on logout (`revoked_tokens`), backend FastAPI `require_roles(...)` dependencies, `audit_logs` writer. |
| **IT Incident Management** | Standardizes IT ticket intake, triage, assignment, SLA tracking, and auditable resolution. | 7 IT categories, 6 lifecycle statuses (`Open` → `Closed`), atomic sequential `INC-YYYY-XXXX` counters, priority-based SLA deadlines (4h/8h/24h/72h), staff-only internal notes, validated file attachments, search/filters/pagination. |
| **AI Incident Intelligence** | Accelerates triage and surfaces historical duplicates without sacrificing human accountability. | Provider-independent `BaseLLMProvider` + Pydantic v2 structured output validation, `TfidfVectorizer` cosine similarity search over authorized tickets, explicit `review_status` accept/reject workflow. |
| **Log Intelligence & ML Anomaly Engine** | Turns raw `.log`, `.txt`, and `.csv` dumps into structured error groups, stack traces, and statistical anomaly alerts without leaking secrets. | Deterministic multi-format parser (`log_parser.py`), regex secret redaction (`redaction.py`), dedicated `LogAnomalyDetectionService` using Pandas feature engineering + Scikit-learn `IsolationForest` + benchmark evaluation (`GET /api/logs/model/evaluation`). |
| **Evidence-Based Root Cause Analysis** | Synthesizes cross-source operational context while clearly separating verified facts from AI speculation. | Correlates incident description, error payloads, linked `log_analysis_jobs`, similar tickets, and RBAC-filtered RAG passages; outputs `observed_evidence`, `potential_root_causes`, `confidence_level`, `uncertainty_notice`, and `resolution_confirmed`. |
| **RAG Knowledge Assistant** | Gives engineers and employees grounded troubleshooting answers backed by internal PDF/TXT runbooks. | `pypdf` / UTF-8 extraction → LangChain `RecursiveCharacterTextSplitter` (700/120) → `SentenceTransformer` (`all-MiniLM-L6-v2`) with offline `hash_fallback` → ChromaDB cosine store + MongoDB chunk metadata → backend RBAC role filtering & insufficient-evidence guard. |
| **IT Operations Copilot** | Enables natural-language operational queries over live authorized tickets and runbooks. | Controlled read-only tool router (`lookup_incident`, `get_monthly_incident_stats`, `get_sla_breached_incidents`, `get_unresolved_summary`, `find_similar_resolved_tickets`, `search_knowledge_base`) + regex guard blocking destructive/mutating requests. |
| **Operational Analytics** | Gives IT leadership visibility into backlog, SLA health, recurring drivers, and engineer workload. | Live MongoDB aggregation pipelines (`analytics_service.py`) powering Recharts Area, Line, and Bar visualizations on Overview Dashboard and Analytics pages. |
| **AI Incident Reports & PDF Export** | Eliminates manual post-incident write-ups without fabricating statistics or resolutions. | Structured 7-section report generator grounded in real incident/log/RCA/timeline documents (`reports` collection) + enterprise ReportLab PDF renderer (`GET /api/reports/{id}/pdf`). |
| **User Management & Settings** | Enables Admins to provision accounts, manage roles/active state, inspect audit logs, and review runtime guardrails. | Admin-only CRUD (`/api/users`), audit log viewer (`/api/users/audit-logs`), profile/password management, and sanitized runtime config endpoint (`/api/settings/runtime`) that never exposes API keys. |

### Partially Implemented / Environment-Dependent Capabilities
- **External LLM Inference**: Full provider adapters for `openai`, `gemini`, `anthropic`, and `ollama` are implemented in [llm_provider.py](backend/app/services/llm_provider.py). When no external API key is supplied (or `LLM_PROVIDER=heuristic`), the platform automatically executes deterministic structured rules and extractive RAG synthesis without calling paid APIs. Live external completions require supplying valid provider credentials in `.env`.
- **Docker Container Runtime Verification**: `docker-compose.yml`, `backend/Dockerfile`, and `frontend/Dockerfile` are implemented and schema-validated (`docker compose config --quiet` exited `0`), but live container startup was not executed on this host because Docker Desktop daemon is stopped locally.

### Planned Enhancements
See [Section 16 — Roadmap](#16-roadmap) for future capabilities not yet implemented.

---

## 5. System Architecture

```mermaid
flowchart TD
    User["User Browser (Red Enterprise React SPA)"] -->|HTTPS / JWT Bearer| Frontend["React 18 + TypeScript + Vite / Nginx"]
    Frontend -->|/api/* REST| API["FastAPI Async Backend (Python 3.12)"]

    subgraph Middleware["API Guardrails & Middleware"]
        API --> CORS["CORS + Security Headers"]
        CORS --> RL["Sliding-Window Rate Limiter"]
        RL --> Auth["JWT Auth & Backend RBAC"]
    end

    subgraph Services["Core Domain & Intelligence Services"]
        Auth --> IncSvc["Incident Lifecycle & SLA Service"]
        Auth --> AISvc["AI Triage & Evidence RCA Service"]
        Auth --> LogSvc["Deterministic Log Parser"]
        Auth --> MLSvc["Isolation Forest ML Anomaly Service"]
        Auth --> RAGSvc["RAG Ingestion & Retrieval Service"]
        Auth --> CopSvc["IT Operations Copilot (Read-Only Tools)"]
        Auth --> AnSvc["MongoDB Analytics Aggregator"]
        Auth --> RepSvc["ReportLab PDF Report Service"]
    end

    LogSvc --> MLSvc
    AISvc --> Redact["Secret & PII Redaction Layer"]
    LogSvc --> Redact
    RAGSvc --> Redact
    CopSvc --> Redact
    RepSvc --> Redact

    Redact --> LLM["Provider-Independent LLM Abstraction\n(OpenAI | Gemini | Anthropic | Ollama | Heuristic)"]

    IncSvc --> Mongo[("MongoDB 7.0\n10 Operational Collections")]
    AISvc --> Mongo
    LogSvc --> Mongo
    AnSvc --> Mongo
    RepSvc --> Mongo
    Auth --> Mongo

    RAGSvc --> Embed["Embedding Engine\n(all-MiniLM-L6-v2 / hash_fallback)"]
    Embed --> Chroma[("ChromaDB 1.0+\nVector Store")]
    RAGSvc --> Mongo
```

For deeper architectural rationale, see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

---

## 6. AI & Machine Learning Workflows

NetOps Lite AI strictly distinguishes **deterministic parsing and conventional machine learning** from **generative LLM reasoning**:

```mermaid
flowchart LR
    subgraph ML["Conventional ML & Deterministic Pipeline (No LLM Required)"]
        L1["Uploaded Log\n(.log / .txt / .csv)"] --> L2["Deterministic Parser\n(Timestamps, Severities,\nStack Traces, Grouping)"]
        L2 --> L3["Pandas Window\nFeature Extraction"]
        L3 --> L4["Scikit-learn\nIsolation Forest\n+ Z-Score Thresholds"]
        L4 --> L5["Statistical Anomaly\nFindings + Disclaimer"]
    end

    subgraph RAG["Document RAG Pipeline (RBAC-Enforced)"]
        D1["Runbook Upload\n(.pdf / .txt)"] --> D2["pypdf / UTF-8\nText Extraction"]
        D2 --> D3["LangChain\nRecursiveCharacterTextSplitter\n(700 / 120)"]
        D3 --> D4["Embeddings\n(SentenceTransformers /\nhash_fallback)"]
        D4 --> D5[("ChromaDB\nCosine Vectors")]
        Q1["User Query"] --> D5
        D5 --> F1["Backend Role Filter\n(user.role in access_roles)"]
        F1 --> G1["Untrusted-Data Guarded\nContext + Citations"]
    end

    L2 --> Red["Secret Redaction\n(JWTs, Keys, Passwords)"]
    G1 --> Red
    Red --> LLMOut["Configured LLM or\nDeterministic Fallback\n+ Pydantic Validation"]
```

| Workflow | Conventional ML / Deterministic Engine | LLM Role (When Configured) | Safety & Integrity Control |
| --- | --- | --- | --- |
| **Incident Triage** | `TfidfVectorizer` + cosine similarity for duplicate ticket detection; domain keyword/impact classifier fallback. | Structured JSON classification, priority/severity suggestion, summary, troubleshooting steps. | Stored as `pending_review`; never modifies ticket fields without explicit engineer acceptance. |
| **Log Intelligence** | Regex timestamp/severity/stack-trace extraction, error signature normalization, Pandas + `IsolationForest` anomaly scoring. | Compact technical narrative & diagnostic action recommendations over *redacted summaries only*. | Raw logs are never sent unredacted; statistical anomalies carry an explicit non-security-confirmation disclaimer. |
| **RAG Knowledge Base** | `RecursiveCharacterTextSplitter`, dense embeddings, ChromaDB cosine search, lexical + cosine relevance threshold. | Grounded answer synthesis citing `[Source N]` inline. | Backend RBAC filters chunks against `access_roles`; `<untrusted_data>` tags defend against prompt injection; returns `sufficient_evidence=false` if coverage is missing. |
| **Root Cause Analysis** | Cross-collection evidence assembly (ticket, linked logs, similar tickets, KB chunks) and evidence-density confidence tiering. | Hypothesis formulation & diagnostic sequencing. | Strictly separates `observed_evidence` from `potential_root_causes`; sets `resolution_confirmed=false` on unresolved incidents. |
| **IT Operations Copilot** | Controlled read-only MongoDB/ChromaDB tool router enforcing caller RBAC. | Conversational synthesis strictly grounded in tool outputs. | Regex guardrail blocks destructive/mutating commands (`safety-guard`). |

Full details: [docs/AI_RAG_WORKFLOW.md](docs/AI_RAG_WORKFLOW.md).

---

## 7. Technology Stack

| Layer | Technologies & Verified Dependencies |
| --- | --- |
| **Frontend** | React `18.3`, TypeScript `5.6`, Vite `5.4`, Tailwind CSS `3.4`, React Router `6.27`, TanStack Query `5.59`, Axios `1.7`, Recharts `2.13`, Lucide React `0.454`, Framer Motion `11.11` |
| **Backend** | Python `3.12`, FastAPI `>=0.115`, Uvicorn, Pydantic v2, Pydantic Settings, Motor `>=3.6` (async MongoDB), PyMongo, PyJWT, bcrypt, python-multipart, ReportLab `>=4.2` |
| **Database** | MongoDB `7.0` (10 operational collections + indexes + aggregation pipelines) |
| **Artificial Intelligence** | LangChain (`langchain-core`, `langchain-text-splitters`, `langchain-openai`, `langchain-google-genai`, `langchain-anthropic`), Ollama HTTP adapter, `pypdf` |
| **Machine Learning** | Scikit-learn (`IsolationForest`, `TfidfVectorizer`, `cosine_similarity`, classification metrics), Pandas, NumPy, Joblib |
| **Vector Search** | ChromaDB `>=1.0.15` (Persistent, HTTP, and Ephemeral modes), Sentence-Transformers (`all-MiniLM-L6-v2`) with offline deterministic `hash_fallback` |
| **DevOps** | Docker, Docker Compose (4 services, persistent volumes, health checks, non-root containers), Nginx unprivileged reverse proxy, PowerShell/Batch/Bash launchers (`run.ps1`, `run.bat`, `run.sh`) |
| **Testing** | Backend: Pytest `9.2`, `pytest-asyncio`, `httpx` (`ASGITransport`), `mongomock-motor` · Frontend: Vitest `2.1`, React Testing Library `16.0`, `@testing-library/user-event`, JSDOM, `tsc --noEmit` |

---

## 8. Project Structure

```text
NetOps Lite/
├── backend/
│   ├── app/
│   │   ├── api/routes/              # Modular REST routers (auth, users, incidents, ai_incidents, logs, knowledge, copilot, analytics, reports, settings, health)
│   │   ├── core/                    # config, database, security, audit, redaction, rate_limit, logging_config
│   │   ├── models/                  # Pydantic v2 schemas (auth, user, incident, ai, log_analysis, knowledge, copilot, analytics, report, common)
│   │   ├── services/                # Domain, AI, ML & RAG engines (llm_provider, incident_service, ai_incident_service, log_parser, anomaly_service, log_intelligence_service, rag_service, rca_service, copilot_service, analytics_service, report_service)
│   │   ├── main.py                  # FastAPI entrypoint, lifespan, middleware, exception handlers
│   │   └── seed.py                  # Idempotent demo seeder (users, incidents, log job, RAG runbooks)
│   ├── sample_data/                 # Synthetic logs (erp_billing_outage.log, auth_events_sample.csv) & 3 troubleshooting runbooks
│   ├── tests/                       # Pytest suite (conftest, auth/RBAC, incidents, AI/RCA, logs/ML, RAG/Copilot/analytics/reports)
│   ├── Dockerfile                   # Non-root Python 3.12 container with CPU PyTorch & healthcheck
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/client.ts            # Axios client with JWT bearer & automatic refresh queue
│   │   ├── components/              # Layout (collapsible sidebar), UI primitives (badges, skeletons, modals, empty/error states)
│   │   ├── context/AuthContext.tsx  # Session state & RBAC helpers
│   │   ├── pages/                   # 12 enterprise pages (LoginRegister, Dashboard, Incidents, IncidentDetail, AIIncidentAnalysis, LogIntelligence, KnowledgeBase, Copilot, Analytics, Reports, UserManagement, Settings)
│   │   ├── types/index.ts           # Strict TypeScript API contracts
│   │   ├── __tests__/app.test.tsx   # Vitest + React Testing Library tests
│   │   ├── App.tsx & index.css      # Routing & Red Enterprise Theme tokens
│   ├── Dockerfile                   # Multi-stage Node 20 build -> unprivileged Nginx 1.27
│   ├── nginx.conf                   # SPA fallback + /api reverse proxy + security headers
│   ├── package.json
│   ├── tailwind.config.js
│   ├── tsconfig.json
│   └── vite.config.ts
├── docs/
│   ├── screenshots/                 # 10 verified 1440x900 live application screenshots
│   ├── ARCHITECTURE.md
│   ├── DATABASE.md
│   ├── API.md
│   ├── AI_RAG_WORKFLOW.md
│   ├── INSTALLATION.md
│   └── TROUBLESHOOTING.md
├── docker-compose.yml               # MongoDB + ChromaDB + FastAPI Backend + Nginx Frontend
├── .env.example                     # Safe environment variable template (no real secrets)
├── run.ps1 / run.bat / run.sh       # Cross-platform one-command project launchers
└── README.md
```

---

## 9. Installation & Local Setup

### Prerequisites
- **Local Development**: Python `3.12+`, Node.js `20+`, npm `10+`, and MongoDB `7.0+` running on `mongodb://localhost:27017`
- **Containerized Deployment**: Docker Engine `24+` and Docker Compose v2+

### 1. Clone & Configure Environment

```bash
git clone https://github.com/manishvenki/NetOps_Lite_AI.git
cd NetOps_Lite_AI
cp .env.example .env
```

Update `JWT_SECRET_KEY` and `JWT_REFRESH_SECRET_KEY` in `.env` with strong random values. Leave `LLM_PROVIDER=heuristic` for zero-cost deterministic mode, or configure `openai`, `gemini`, `anthropic`, or `ollama`.

### 2. Option A — One-Command Launcher (Fastest)

**Windows (PowerShell or double-click `run.bat`)**:
```powershell
.\run.ps1 -Seed                  # Seed demo data & start backend (8000) + frontend (5173)
.\run.ps1 -HashEmbeddings -Seed  # Instant offline embeddings (no HuggingFace model download)
.\run.ps1 -Docker -Seed          # Build and run the 4-service Docker Compose stack
```

**macOS / Linux**:
```bash
chmod +x run.sh
./run.sh --seed
```

### 3. Option B — Manual Local Setup

```bash
# Terminal 1 — FastAPI Backend
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1      # macOS/Linux: source .venv/bin/activate
pip install --prefer-binary torch --index-url https://download.pytorch.org/whl/cpu
pip install --prefer-binary -r requirements.txt
python -m app.seed
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# Terminal 2 — React Frontend
cd frontend
npm install
npm run dev
```

### 4. Option C — Docker Compose

```bash
docker compose up --build -d
docker compose exec backend python -m app.seed
```

### Access URLs & Seeded Local Accounts

| Service | Local Dev URL | Docker Compose URL |
| --- | --- | --- |
| **Web Application** | `http://127.0.0.1:5173` | `http://localhost:3000` |
| **Backend Health** | `http://127.0.0.1:8000/api/health` | `http://localhost:8000/api/health` |
| **Swagger OpenAPI** | `http://127.0.0.1:8000/api/docs` | `http://localhost:8000/api/docs` |

Seeded development accounts created by `python -m app.seed` *(change or remove before any shared deployment)*:
- **Administrator**: `admin@netopslite.ai` / `AdminPassword123!`
- **IT Support Engineer**: `marcus.support@netopslite.ai` / `SupportPassword123!`
- **IT Support Engineer**: `priya.support@netopslite.ai` / `SupportPassword123!`
- **Employee**: `employee@netopslite.ai` / `EmployeePassword123!`

Full setup guide: [docs/INSTALLATION.md](docs/INSTALLATION.md).

---

## 10. Environment Variables

All configuration is defined in [.env.example](.env.example). Never commit `.env` or real secrets.

| Variable | Default / Example | Description |
| --- | --- | --- |
| `APP_NAME` / `APP_ENV` / `LOG_LEVEL` | `NetOps Lite AI` / `development` / `INFO` | Service metadata, runtime environment, and JSON log verbosity |
| `JWT_SECRET_KEY` / `JWT_REFRESH_SECRET_KEY` | *(required 32+ char secrets)* | Independent signing secrets for JWT access and refresh tokens |
| `ACCESS_TOKEN_EXPIRE_MINUTES` / `REFRESH_TOKEN_EXPIRE_DAYS` | `30` / `7` | Token lifetimes |
| `CORS_ORIGINS` | `http://localhost:5173,http://localhost:3000` | Comma-separated allowed browser origins |
| `RATE_LIMIT_REQUESTS_PER_MINUTE` | `120` | Sliding-window per-IP API rate limit |
| `MONGODB_URI` / `MONGODB_DB_NAME` | `mongodb://localhost:27017` / `netops_lite_ai` | MongoDB connection string and database name |
| `CHROMA_MODE` / `CHROMA_HOST` / `CHROMA_PORT` | `persistent` / `localhost` / `8001` | Vector store mode (`persistent`, `http`, or `ephemeral`) |
| `CHROMA_PERSIST_DIR` / `CHROMA_COLLECTION_NAME` | `./chroma_data` / `netops_knowledge_base` | Local vector persistence path and collection name |
| `UPLOAD_DIR` / `MAX_LOG_UPLOAD_MB` / `MAX_DOC_UPLOAD_MB` / `MAX_ATTACHMENT_UPLOAD_MB` | `./uploads` / `10` / `15` / `10` | Safe upload directory and strict size caps (MB) |
| `EMBEDDING_PROVIDER` / `EMBEDDING_MODEL_NAME` | `sentence_transformers` / `all-MiniLM-L6-v2` | Dense embedding engine (`sentence_transformers` or offline `hash_fallback`) |
| `LLM_PROVIDER` / `LLM_MODEL` / `LLM_TEMPERATURE` / `LLM_MAX_TOKENS` | `heuristic` / `gpt-4o-mini` / `0.2` / `1500` | Provider abstraction (`openai`, `gemini`, `anthropic`, `ollama`, `heuristic`) |
| `OPENAI_API_KEY` / `GEMINI_API_KEY` / `ANTHROPIC_API_KEY` / `OLLAMA_BASE_URL` | *(empty)* / `http://localhost:11434` | Backend-only LLM provider credentials (never exposed to frontend) |
| `REDACT_SENSITIVE_DATA` / `CUSTOM_REDACTION_PATTERNS` | `true` / *(optional `\|\|`-delimited regex)* | Secret & PII redaction prior to external LLM prompts |
| `VITE_API_BASE_URL` | `http://localhost:8000/api` | Frontend API base path (`/api` when served behind Nginx) |

---

## 11. API Documentation

Interactive Swagger UI (`/api/docs`) and ReDoc (`/api/redoc`) are auto-generated by FastAPI. Full endpoint reference: [docs/API.md](docs/API.md).

| Route Group | Methods & Endpoints | Purpose | Auth / RBAC |
| --- | --- | --- | --- |
| **Health & Settings** | `GET /api/health`, `GET /api/settings/runtime` | Health & MongoDB ping; non-sensitive runtime config | Public (`/health`); Authenticated (`/settings/runtime`) |
| **Auth** | `POST /api/auth/register`, `/login`, `/refresh`, `/logout`, `GET/PATCH /api/auth/me`, `POST /api/auth/change-password` | Account lifecycle, JWT issuance, refresh rotation, logout revocation | Public (`/register`, `/login`, `/refresh`); Authenticated (others) |
| **Users & Audit** | `GET /api/users`, `GET /api/users/engineers`, `POST/PATCH/DELETE /api/users/{id}`, `GET /api/users/audit-logs` | Directory, role provisioning, deactivation, security audit trail | Staff (`GET /users`, `/engineers`); **Admin only** (mutations & audit logs) |
| **Incidents** | `GET/POST /api/incidents`, `GET/PATCH/DELETE /api/incidents/{id}`, `POST /{id}/comments`, `POST/GET /{id}/attachments` | Ticket CRUD, SLA tracking, comments/internal notes, file attachments | Authenticated (Employees scoped to own tickets; Staff for triage/internal notes; Admin for delete) |
| **AI Triage & RCA** | `POST /api/ai/incidents/{id}/analyze`, `GET /{id}/analyses`, `POST /analyses/{id}/review`, `POST /api/ai/incidents/rca`, `GET /{id}/rca` | Structured triage + duplicate matching, explicit human review, evidence-based RCA | Authenticated (ownership enforced); **Staff only** for review/apply |
| **Log Intelligence** | `POST /api/logs/analyze`, `GET /api/logs`, `GET /api/logs/{job_id}`, `GET /api/logs/model/evaluation` | Upload `.log/.txt/.csv`, parse & redact, Isolation Forest anomaly detection & benchmark | Authenticated (Employees scoped to own uploads) |
| **Knowledge (RAG)** | `POST /api/knowledge/documents`, `GET /api/knowledge/documents`, `DELETE /documents/{id}`, `POST /api/knowledge/query` | Ingest `.pdf/.txt` into ChromaDB, role-filtered listing & semantic RAG Q&A | **Staff only** (upload/delete); Authenticated + **Role-Filtered** (list/query) |
| **AI Copilot** | `POST /api/copilot/chat` | Conversational IT Ops assistant with controlled read-only tools & safety guard | Authenticated (all tool queries RBAC-scoped) |
| **Analytics & Reports** | `GET /api/analytics/overview`, `POST /api/reports/generate`, `GET /api/reports`, `GET /api/reports/{id}`, `GET /api/reports/{id}/pdf` | Real MongoDB operational aggregations, structured reports & ReportLab PDF export | Authenticated (scoped by role) |

---

## 12. Database Design

MongoDB (`netops_lite_ai`) persists structured transactional data across **10 core collections** (plus `counters` and `revoked_tokens`), while ChromaDB (`netops_knowledge_base`) independently stores dense vector embeddings and chunk text without duplicating full document bodies in MongoDB:

| Collection | Responsibility | Key Indexes |
| --- | --- | --- |
| `users` | User accounts, `bcrypt` password hashes, role, department, active flag | `email` (unique), `role`, `is_active` |
| `incidents` | Tickets (`INC-YYYY-XXXX`), SLA due timestamps, assignment, resolution, attachment metadata | `ticket_ref` (unique), `(status, priority)`, `category`, `reporter_id`, `assignee_id`, `created_at`, `sla_due_at` |
| `incident_comments` | Public comments and staff-only internal notes (`is_internal`) | `(incident_id, created_at)` |
| `incident_activities` | Chronological ticket timeline (creation, edits, AI triage reviews, uploads) | `(incident_id, created_at desc)` |
| `log_analysis_jobs` | Parsed stats, timeline buckets, error groups, stack traces, anomalies, redaction counts | `(uploaded_by, created_at desc)`, `incident_id`, `status` |
| `knowledge_documents` | Document metadata, `access_roles` RBAC list, chunk counts | `created_at desc`, `category`, `access_roles`, `uploaded_by` |
| `knowledge_chunks_metadata` | Lightweight `vector_id` pointers to ChromaDB chunks | `(document_id, chunk_index)`, `vector_id` (unique) |
| `ai_analysis_results` | Structured AI triage recommendations (`review_status`, `applied_fields`) and RCA runs | `(incident_id, analysis_type, created_at desc)` |
| `reports` | Generated incident intelligence reports (`RPT-YYYY-XXXX`) | `(incident_id, created_at desc)`, `generated_by` |
| `audit_logs` | Security and compliance trail (auth, RBAC edits, uploads, PDF exports, blocked Copilot calls) | `created_at desc`, `actor_id`, `action`, `resource_type` |

Full schema documentation: [docs/DATABASE.md](docs/DATABASE.md).

---

## 13. Security

Implemented security controls verified in code and automated tests:

- **Password & Token Security**: Passwords hashed with `bcrypt` (12 salt rounds); JWT access & refresh tokens use separate secrets and `type` claims; logout persists revoked refresh token `jti` values in MongoDB.
- **Backend-Enforced RBAC**: Role checks (`Administrator`, `IT Support Engineer`, `Employee`) and ticket/log ownership checks run on FastAPI dependencies and service methods—never relying on UI hiding alone.
- **Upload Validation & Path Safety**: Strict allowlists per endpoint (`.log/.txt/.csv` for logs, `.pdf/.txt` for knowledge docs, safe set for attachments), binary null-byte rejection on text logs, configurable MB limits, and UUID-renamed storage paths preventing path traversal.
- **Input Sanitization & Rate Limiting**: Control-character stripping and HTML escaping (`sanitize_text`), Pydantic request validation, explicit CORS allowlists, security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`), and per-IP sliding-window API rate limiting (`429` + `Retry-After`).
- **AI Data Protection & Prompt-Injection Defense**: Automatic redaction of private keys, Bearer tokens, JWTs, AWS keys, API keys, password pairs, DB URI credentials, SSNs, and card numbers before external LLM calls; `<untrusted_data>` wrapping with system directives forbidding instruction overrides; RBAC filtering on ChromaDB retrieval; strict Pydantic validation of LLM JSON outputs; read-only Copilot tool policy blocking destructive commands.
- **Audit Logging**: Sensitive security and operational actions persist immutable entries to `audit_logs`.

---

## 14. Testing & Verification

All automated suites run offline without calling paid external APIs (mocked LLM providers, `mongomock-motor`, ephemeral ChromaDB).

**Verified on `2026-12-16`:**

| Suite | Command | Verified Result |
| --- | --- | --- |
| **Backend Pytest Suite** | `cd backend && pytest -v` | **11 / 11 passed** (auth & refresh revocation, RBAC enforcement, incident lifecycle & attachment security, mocked & unavailable LLM fallback, secret redaction, `.log`/`.csv` parsing, Isolation Forest benchmark evaluation, RAG RBAC & citations, Copilot destructive-command guard, analytics, ReportLab PDF export) |
| **Frontend TypeScript Check** | `cd frontend && npm run typecheck` | **Passed** (`0` errors) |
| **Frontend Component & Form Tests** | `cd frontend && npm run test` | **3 / 3 passed** (Vitest + React Testing Library) |
| **Frontend Production Build** | `cd frontend && npm run build` | **Passed** (`tsc --noEmit && vite build`, code-split chunks, `0` warnings) |
| **Live Stack E2E & Browser Check** | FastAPI (`8000`) + Vite (`5173`) + MongoDB (`27017`) + Headless Chrome (`1440×900`) | **10 / 10 live workflows passed**, **10 / 10 screenshots verified**, **`0` browser console/runtime errors**, Isolation Forest benchmark: `Precision 0.8462`, `Recall 1.0000`, `F1 0.9167`, `Accuracy 0.9833` on 120-window synthetic dataset |
| **Docker Compose Schema** | `docker compose config --quiet` | **Passed** (exit code `0`) |

---

## 15. Troubleshooting

- **MongoDB disconnected in `/api/health`**: Confirm the local MongoDB service is listening on `127.0.0.1:27017` (or use `.\run.ps1 -Docker` to run containerized MongoDB).
- **First-run Hugging Face download stalls on Windows**: Set `HF_HUB_DISABLE_XET=1` (handled automatically by `run.ps1` / `run.sh`), or run with `EMBEDDING_PROVIDER=hash_fallback` (`.\run.ps1 -HashEmbeddings -Seed`) for instant offline embeddings. Keep the same `EMBEDDING_PROVIDER` across seeding and serving.
- **External LLM shows `heuristic` fallback**: Verify `LLM_PROVIDER` and its matching API key are set in `.env` and restart the backend; deterministic fallback activates intentionally whenever keys are absent or external endpoints time out.
- **Upload returns `400` or `413`**: Confirm file extension is allowed (`.log/.txt/.csv` for Log Intelligence; `.pdf/.txt` for Knowledge Base), contains plain text (no null bytes), and is within configured MB caps.

See [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) for the complete guide.

---

## 16. Roadmap

Future enhancements planned beyond the current verified implementation:

- [ ] **GitHub Actions CI/CD**: Automated backend `pytest`, frontend `tsc`/`vitest`/`vite build`, and container image checks on pull requests.
- [ ] **Distributed Rate Limiting & Token Blacklist**: Optional Redis backend for multi-replica horizontal API scaling.
- [ ] **Multi-Tenant Organization Isolation**: Workspace/tenant partitioning across MongoDB collections and ChromaDB namespaces.
- [ ] **Real-Time Notifications & WebSockets**: Live SLA breach alerts and incident assignment push updates.
- [ ] **Production Log Model Retraining Pipeline**: Scheduled Isolation Forest retraining and drift evaluation on historical organizational logs.
- [ ] **SSO / OIDC Enterprise Login**: Native SAML 2.0 / OIDC integration alongside local JWT authentication.

---

## 17. Contributing

Contributions are welcome via standard GitHub pull requests:

1. Fork the repository and create a feature branch (`git checkout -b feat/your-improvement`).
2. Keep changes modular and strictly aligned with the IT Incident & Log Intelligence scope (do not add network discovery/SNMP/ICMP monitoring features).
3. Add or update unit/integration tests (`pytest` and/or `vitest`) without relying on paid external APIs.
4. Run `cd backend && pytest -v` and `cd frontend && npm run typecheck && npm run test && npm run build`.
5. Never commit `.env`, credentials, tokens, or raw sensitive logs.
6. Open a clear pull request describing the change, verification steps, and screenshots for UI updates.

---

## 18. License

No `LICENSE` file is currently present in this repository. All rights remain reserved by the repository owner until an explicit open-source or commercial license is added.

---

## 19. Author & Acknowledgements

- **Author & Maintainer**: [@manishvenki](https://github.com/manishvenki)
- **Repository**: [https://github.com/manishvenki/NetOps_Lite_AI](https://github.com/manishvenki/NetOps_Lite_AI)
- **Additional Documentation**: [Architecture](docs/ARCHITECTURE.md) · [Database Design](docs/DATABASE.md) · [API Reference](docs/API.md) · [AI & RAG Workflows](docs/AI_RAG_WORKFLOW.md) · [Installation Guide](docs/INSTALLATION.md) · [Troubleshooting](docs/TROUBLESHOOTING.md)
