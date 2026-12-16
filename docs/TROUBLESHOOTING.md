# NetOps Lite AI — Troubleshooting & Known Limitations

## Common Issues & Fixes

### 1. Backend Health Reports `mongodb: disconnected`
- Confirm MongoDB is running (`Get-Service MongoDB` on Windows or `systemctl status mongod` on Linux) and listening on port `27017`.
- Verify `MONGODB_URI` in `.env`. When running via Docker Compose, `MONGODB_URI` must point to `mongodb://mongodb:27017`.

### 2. ChromaDB Connection or First-Run Embedding Delay
- With `EMBEDDING_PROVIDER=sentence_transformers`, the first run downloads `all-MiniLM-L6-v2` (~90 MB) from Hugging Face. On Windows networks where Hugging Face Xet transfers stall, set `HF_HUB_DISABLE_XET=1`.
- For air-gapped or fast CI environments, set `EMBEDDING_PROVIDER=hash_fallback` in `.env` (use the same embedding provider for both seeding and serving so vector dimensions match).
- For local non-Docker runs, keep `CHROMA_MODE=persistent` (writes to `./chroma_data`). In Docker Compose, `CHROMA_MODE=http` connects to the `chromadb` service.

### 3. External LLM Provider Unavailable / Fallback Mode Active
- If `LLM_PROVIDER` is `openai`, `gemini`, or `anthropic` without a corresponding API key (or if the external endpoint times out), NetOps Lite AI automatically falls back to deterministic local rules (`heuristic`) and displays this clearly in the UI and API responses (`provider_used: "heuristic"`).
- To enable live LLM completions, set `LLM_PROVIDER` and its matching key in `.env` and restart the backend.

### 4. File Upload Rejected (400 / 413)
- Log Intelligence accepts only plain-text `.log`, `.txt`, and `.csv` files up to `MAX_LOG_UPLOAD_MB` (default 10 MB). Binary files containing null bytes are rejected.
- Knowledge Base accepts only `.pdf` and `.txt` files up to `MAX_DOC_UPLOAD_MB` (default 15 MB).
- Ticket attachments allow `.log`, `.txt`, `.csv`, `.pdf`, `.png`, `.jpg`, `.jpeg`, and `.json` up to `MAX_ATTACHMENT_UPLOAD_MB` (default 10 MB).

### 5. Docker Compose Cannot Connect to Daemon
- Ensure Docker Desktop (Windows/macOS) or the Docker Engine service (Linux) is started before running `docker compose up --build -d`.

## Documented Scope & Known Limitations

- **External LLM Integration**: Automated tests mock external LLM providers and run offline; live external LLM inference requires configuring valid provider credentials in `.env`.
- **Single-Instance Rate Limiting**: The built-in sliding-window rate limiter uses in-memory per-process buckets. Multi-replica horizontal deployments should back rate limiting with Redis or an API gateway.
- **ML Anomaly Benchmark**: Isolation Forest evaluation metrics (`GET /api/logs/model/evaluation`) are measured against a reproducible 120-window synthetic operational log dataset (`seed=99`). Organizations should re-evaluate thresholds on historical production logs once collected.
- **No Network Infrastructure Monitoring**: By design, NetOps Lite AI excludes SNMP, ICMP ping, subnet scanning, IP/MAC discovery, Zabbix, and router/switch topology features.
