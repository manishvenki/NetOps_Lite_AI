# NetOps Lite AI — System Architecture

## 1. Repository Audit & Architectural Decisions

An initial audit of `https://github.com/manishvenki/NetOps_Lite_AI.git` confirmed an empty greenfield repository with no legacy Flask backend or conflicting infrastructure code. Accordingly, NetOps Lite AI was architected natively on **FastAPI + Python 3.12 + MongoDB (Motor async) + ChromaDB + LangChain + Sentence-Transformers + Scikit-learn + React/TypeScript/Vite/Tailwind CSS**.

### Strict Scope Separation
NetOps Lite AI is strictly an **IT Operations & Incident Intelligence Platform**. By architectural design, it contains **zero** network discovery, LAN subnet scanning, IP/MAC inventory, SNMP/ICMP polling, Zabbix connectors, router/switch monitoring, or network topology features.

## 2. High-Level Component Architecture

```
┌───────────────────────────────────────────────────────────────────────────┐
│                 React 18 + TypeScript + Tailwind (Red Enterprise UI)      │
│  12 Modules: Auth | Dashboard | Incidents | Detail | AI Triage & RCA      │
│  Log Intelligence | Knowledge Base (RAG) | Copilot | Analytics | Reports  │
│  User Management | Settings                                               │
└───────────────────────────────────┬───────────────────────────────────────┘
                                    │ HTTPS / REST (JWT Bearer + Refresh)
┌───────────────────────────────────▼───────────────────────────────────────┐
│                   FastAPI Backend (Async Python 3.12)                     │
│  Middleware: CORS | Sliding-Window Rate Limiter | Security Headers | Logs │
│  Auth & RBAC: bcrypt + PyJWT (Administrator / IT Support / Employee)      │
│                                                                           │
│  ┌───────────────┐ ┌──────────────────┐ ┌──────────────┐ ┌─────────────┐  │
│  │ Incident      │ │ Log Parser & ML  │ │ RAG Pipeline │ │ Analytics & │  │
│  │ Lifecycle     │ │ Isolation Forest │ │ LangChain +  │ │ ReportLab   │  │
│  │ & SLA Engine  │ │ Anomaly Service  │ │ ChromaDB     │ │ PDF Engine  │  │
│  └───────┬───────┘ └────────┬─────────┘ └──────┬───────┘ └──────┬──────┘  │
│          │                  │                  │                │         │
│  ┌───────▼──────────────────▼──────────────────▼────────────────▼──────┐  │
│  │ Provider-Independent LLM Abstraction + Secret Redaction Guardrails  │  │
│  │ (OpenAI | Gemini | Anthropic | Ollama | Deterministic Heuristic)    │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
└──────────────────────────┬─────────────────────────────┬──────────────────┘
                           │                             │
             ┌─────────────▼─────────────┐ ┌─────────────▼─────────────┐
             │      MongoDB 7.0          │ │       ChromaDB 1.0+       │
             │ 10 Operational Collections│ │ Vector Embeddings & Chunks│
             │ + Indexes & Aggregations  │ │ + RBAC Metadata Filtering │
             └───────────────────────────┘ └───────────────────────────┘
```

## 3. Core Architectural Principles

1. **Backend-Enforced RBAC**: Every route enforces role and record-ownership rules on the server (`Administrator`, `IT Support Engineer`, `Employee`). UI hiding is strictly secondary.
2. **Human-in-the-Loop AI**: AI incident triage outputs validated JSON recommendations stored as `pending_review`. Tickets are **never** silently mutated by AI.
3. **Deterministic-First Log Analysis**: Raw `.log`, `.txt`, and `.csv` uploads are parsed deterministically (timestamps, severities, error signatures, stack traces) and redacted for secrets/tokens *before* compact summaries are passed to any external LLM.
4. **Evidence vs. Inference Separation**: Root Cause Analysis explicitly separates `observed_evidence` from AI-inferred `potential_root_causes`, surfaces uncertainty when telemetry is sparse, and never falsely marks an incident resolved.
5. **Untrusted Data Isolation**: All user text, uploaded logs, and RAG document passages are wrapped in `<untrusted_data>` delimiters with system instructions preventing prompt injection.
