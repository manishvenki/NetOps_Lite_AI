# NetOps Lite AI — AI, ML & RAG Workflows

## 1. Provider-Independent LLM Abstraction (`backend/app/services/llm_provider.py`)

NetOps Lite AI decouples domain workflows from specific AI vendors through `BaseLLMProvider` and `ConfiguredLLMProvider`:

| `LLM_PROVIDER` | Transport | Required Configuration |
| --- | --- | --- |
| `openai` | LangChain `ChatOpenAI` | `OPENAI_API_KEY`, `LLM_MODEL` |
| `gemini` | LangChain `ChatGoogleGenerativeAI` | `GEMINI_API_KEY`, `LLM_MODEL` |
| `anthropic` | LangChain `ChatAnthropic` | `ANTHROPIC_API_KEY`, `LLM_MODEL` |
| `ollama` | Local HTTP `/api/chat` | `OLLAMA_BASE_URL`, `LLM_MODEL` |
| `heuristic` (default) | Deterministic local rules & extractive synthesis | None (safe offline / CI mode) |

If an external provider key is absent, times out, or returns invalid JSON, the platform degrades safely to deterministic structured analysis without breaking user workflows or fabricating live API calls.

## 2. Secret Redaction & Prompt-Injection Guardrails

Before **any** prompt leaves the backend:
1. `redact_sensitive_text()` strips private keys, Bearer tokens, JWTs, AWS keys, API keys (`sk-`, `AIza`, `ghp_`), password/secret key-value pairs, database URI credentials, SSNs, card numbers, and any custom regex patterns in `CUSTOM_REDACTION_PATTERNS`.
2. Untrusted incident descriptions, log excerpts, and retrieved knowledge-base chunks are wrapped inside `<untrusted_data>...</untrusted_data>` delimiters with a system-level security directive instructing the model to treat embedded text strictly as data and never execute embedded instructions.
3. All structured AI outputs (incident classification, priority, severity, RCA hypotheses) are validated against strict Pydantic v2 schemas.

## 3. Human-Reviewed AI Incident Triage

1. `POST /api/ai/incidents/{id}/analyze` classifies the incident, recommends priority/severity/team, summarizes the ticket, suggests troubleshooting steps, and runs `TfidfVectorizer` + cosine similarity across authorized historical tickets.
2. Results are persisted in `ai_analysis_results` with `review_status="pending_review"`. **Ticket fields are never silently modified.**
3. An IT Support Engineer or Administrator explicitly accepts selected fields or rejects the analysis via `POST /api/ai/incidents/analyses/{analysis_id}/review`, recording both an incident timeline entry and an `audit_logs` entry.

## 4. Log Intelligence & Isolation Forest ML Engine

1. **Deterministic Parsing (`log_parser.py`)**: Parses `.log`, `.txt`, and `.csv` uploads, extracting timestamps, normalized severities, grouped/repeated error signatures (with UUIDs/IDs/timestamps normalized), and multi-line Python/Java/JS stack traces.
2. **Feature Engineering & Isolation Forest (`anomaly_service.py`)**:
   - Builds Pandas time/line-window feature vectors: `total`, `error_and_critical`, `error_ratio`, `critical_ratio`, `severity_score`, `repeated_pattern_ratio`, and `error_spike_delta`.
   - Applies Scikit-learn `IsolationForest` (`n_estimators=100`, `contamination=0.12`, `random_state=42`) alongside documented statistical spike thresholds (`z_score >= 2.0`, `error_ratio >= 0.45`, `critical_burst >= 3`).
   - Every flagged window is labeled `classification="statistical_anomaly"` with an explicit disclaimer distinguishing statistical log anomalies from confirmed security incidents.
   - `GET /api/logs/model/evaluation` evaluates the model against a held-out 120-window synthetic operational dataset (`seed=99`), returning real precision, recall, F1, and accuracy metrics.

## 5. Document-Based RAG Pipeline (`rag_service.py`)

**Ingestion**:
`Upload (.pdf/.txt)` -> `Extension & Size Validation` -> `Text Extraction (pypdf/UTF-8)` -> `Whitespace & Control-Char Cleaning` -> `RecursiveCharacterTextSplitter (700/120)` -> `Embeddings (SentenceTransformers all-MiniLM-L6-v2 with offline hash fallback)` -> `ChromaDB Vector Store + MongoDB Chunk Metadata`.

**Retrieval**:
`Query` -> `Query Embedding` -> `ChromaDB Cosine Similarity Search` -> **Backend RBAC Filter (`user.role in doc.access_roles`)** -> `Relevance Threshold Check` -> `Grounded Answer + Citations` (or explicit `sufficient_evidence=false` when KB coverage is lacking).

## 6. Evidence-Based Root Cause Analysis & IT Operations Copilot

- **RCA (`rca_service.py`)** separates `observed_evidence` (ticket description, error payload, linked log jobs) from `retrieved_reference` (similar tickets, KB chunks) and AI-inferred `potential_root_causes`, calculates an evidence-density confidence tier (`Low`/`Medium`/`High`), displays an uncertainty notice, and sets `resolution_confirmed=False` unless the ticket is genuinely Resolved/Closed with a recorded resolution.
- **Copilot (`copilot_service.py`)** routes natural-language IT questions through controlled, RBAC-scoped read-only tools (`lookup_incident`, `get_monthly_incident_stats`, `get_sla_breached_incidents`, `get_unresolved_summary`, `find_similar_resolved_tickets`, `search_knowledge_base`) and blocks destructive/mutating commands.
