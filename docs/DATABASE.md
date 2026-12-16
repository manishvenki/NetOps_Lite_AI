# NetOps Lite AI — Database Design (MongoDB + ChromaDB)

## 1. Storage Separation Strategy

- **MongoDB (`netops_lite_ai`)** stores transactional operational data, RBAC identities, incident lifecycles, log analysis outputs, AI/RCA records, reports, lightweight chunk pointers, and security audit trails.
- **ChromaDB (`netops_knowledge_base`)** independently manages dense vector embeddings (`384`-dim normalized cosine space), chunk text, and retrieval metadata. Full document bodies are not duplicated inside MongoDB chunk metadata.

## 2. MongoDB Collections & Indexes

| Collection | Purpose | Key Indexes |
| --- | --- | --- |
| `users` | Accounts, `bcrypt` password hashes, role (`Administrator`, `IT Support Engineer`, `Employee`), active status | `email` (unique), `role`, `is_active` |
| `incidents` | IT incident tickets (`INC-YYYY-XXXX`), SLA due timestamps, assignment, resolution fields, attachment metadata | `ticket_ref` (unique), `(status, priority)`, `category`, `reporter_id`, `assignee_id`, `created_at` (desc), `sla_due_at` |
| `incident_comments` | Public comments and staff-only internal notes (`is_internal: bool`) | `(incident_id, created_at)` |
| `incident_activities` | Chronological audit trail of ticket creation, status transitions, AI reviews, and uploads | `(incident_id, created_at desc)` |
| `log_analysis_jobs` | Deterministic parsing stats, timeline buckets, grouped errors, stack traces, Isolation Forest anomalies, redaction counts | `(uploaded_by, created_at desc)`, `incident_id`, `status` |
| `knowledge_documents` | Uploaded PDF/TXT metadata, `access_roles` RBAC array, chunk counts | `created_at` (desc), `category`, `access_roles`, `uploaded_by` |
| `knowledge_chunks_metadata` | Lightweight chunk index and `vector_id` pointers to ChromaDB (avoids duplicating full document text) | `(document_id, chunk_index)`, `vector_id` (unique) |
| `ai_analysis_results` | Structured AI triage recommendations (`review_status`, `applied_fields`) and evidence-based RCA results | `(incident_id, analysis_type, created_at desc)` |
| `reports` | Generated post-incident reports (`RPT-YYYY-XXXX`) grounded in ticket/log/RCA facts | `(incident_id, created_at desc)`, `generated_by` |
| `audit_logs` | Security and compliance log covering logins, role updates, ticket mutations, RAG uploads, PDF exports, and blocked Copilot commands | `created_at` (desc), `actor_id`, `action`, `resource_type` |

Supporting utility collections: `counters` (atomic sequential reference numbers for `INC-YYYY-XXXX` and `RPT-YYYY-XXXX`) and `revoked_tokens` (invalidated refresh token JTIs on logout).

## 3. SLA Target Policy

Calculated automatically on incident creation and recalculated when priority changes:

- **Critical**: 4 hours
- **High**: 8 hours
- **Medium**: 24 hours
- **Low**: 72 hours
