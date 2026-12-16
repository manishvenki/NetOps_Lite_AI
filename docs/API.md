# NetOps Lite AI — REST API Reference

Interactive OpenAPI documentation is automatically served at:
- Swagger UI: `http://localhost:8000/api/docs`
- ReDoc: `http://localhost:8000/api/redoc`
- OpenAPI JSON: `http://localhost:8000/api/openapi.json`

All protected routes require `Authorization: Bearer <access_token>`.

## Health & Runtime
- `GET /api/health` — Service health, MongoDB ping, active LLM provider, ChromaDB mode.
- `GET /api/settings/runtime` — Non-sensitive runtime AI/RAG, security, and ML threshold configuration.

## Authentication (`/api/auth/*`)
- `POST /api/auth/register` — Register user (first user in empty DB becomes Administrator; subsequent self-registrations default to Employee).
- `POST /api/auth/login` — Authenticate and issue JWT access + refresh tokens.
- `POST /api/auth/refresh` — Rotate access/refresh tokens using a valid non-revoked refresh token.
- `POST /api/auth/logout` — Revoke refresh token JTI and record audit event.
- `GET /api/auth/me` / `PATCH /api/auth/me` — Read or update caller profile.
- `POST /api/auth/change-password` — Change caller password.

## Users & RBAC (`/api/users/*`)
- `GET /api/users` *(Admin / IT Support)* — Paginated user directory with search and role filter.
- `GET /api/users/engineers` *(Admin / IT Support)* — Active assignable engineers list.
- `POST /api/users` *(Admin only)* — Create user with explicit role.
- `PATCH /api/users/{user_id}` *(Admin only)* — Update role, department, or active status.
- `DELETE /api/users/{user_id}` *(Admin only)* — Deactivate user account.
- `GET /api/users/audit-logs` *(Admin only)* — Paginated security audit log trail.

## Incident Management (`/api/incidents/*`)
- `GET /api/incidents` — Search, filter (`status`, `priority`, `category`, `assignee_id`, `sla_breached`), and paginate incidents (Employees restricted to their own tickets).
- `POST /api/incidents` — Create incident ticket (`INC-YYYY-XXXX`).
- `GET /api/incidents/{incident_id}` — Ticket detail with attachments, activities, and RBAC-filtered comments (internal notes hidden from Employees).
- `PATCH /api/incidents/{incident_id}` — Update ticket fields, status, assignee, or resolution (triage/status/resolution restricted to Staff).
- `DELETE /api/incidents/{incident_id}` *(Admin only)* — Delete incident.
- `POST /api/incidents/{incident_id}/comments` — Add public comment or staff-only internal note.
- `POST /api/incidents/{incident_id}/attachments` — Upload validated attachment (`.log`, `.txt`, `.csv`, `.pdf`, `.png`, `.jpg`, `.jpeg`, `.json`).
- `GET /api/incidents/{incident_id}/attachments/{attachment_id}` — Download authorized attachment.

## AI Incident Intelligence & RCA (`/api/ai/incidents/*`)
- `POST /api/ai/incidents/{incident_id}/analyze` — Run structured AI triage + TF-IDF duplicate similarity detection (`review_status="pending_review"`).
- `GET /api/ai/incidents/{incident_id}/analyses` — List historical AI triage analyses for an incident.
- `POST /api/ai/incidents/analyses/{analysis_id}/review` *(Staff only)* — Explicitly accept (selected fields) or reject AI recommendations.
- `POST /api/ai/incidents/rca` — Run evidence-based Root Cause Analysis combining ticket, logs, historical tickets, and RBAC-filtered KB chunks.
- `GET /api/ai/incidents/{incident_id}/rca` — List RCA runs for an incident.

## Log Intelligence & ML (`/api/logs/*`)
- `POST /api/logs/analyze` — Upload `.log`, `.txt`, or `.csv` for deterministic parsing, secret redaction, Isolation Forest anomaly detection, and related incident suggestions.
- `GET /api/logs` — List authorized log analysis jobs.
- `GET /api/logs/{job_id}` — Detailed log analysis output including timeline series, error groups, stack traces, and anomalies.
- `GET /api/logs/model/evaluation` — Evaluate Isolation Forest model against benchmark synthetic operational dataset (precision, recall, F1, accuracy).

## RAG Knowledge Base (`/api/knowledge/*`)
- `POST /api/knowledge/documents` *(Staff only)* — Ingest `.pdf` or `.txt` into ChromaDB with RBAC `access_roles`.
- `GET /api/knowledge/documents` — List knowledge documents authorized for the caller's role.
- `DELETE /api/knowledge/documents/{doc_id}` *(Staff only)* — Delete document metadata and ChromaDB vectors.
- `POST /api/knowledge/query` — Semantic RAG query with RBAC enforcement, citations, and insufficient-evidence guard.

## IT Operations Copilot (`/api/copilot/*`)
- `POST /api/copilot/chat` — Conversational assistant executing controlled read-only operational tools with destructive-command blocking.

## Analytics & Reports (`/api/analytics/*`, `/api/reports/*`)
- `GET /api/analytics/overview` — Real MongoDB aggregations for KPIs, SLA compliance, trends, distributions, recurring hotspots, and engineer workload.
- `POST /api/reports/generate` — Generate structured post-incident report grounded strictly in real records.
- `GET /api/reports` / `GET /api/reports/{report_id}` — List or view generated reports.
- `GET /api/reports/{report_id}/pdf` — Download enterprise ReportLab PDF export.
