from datetime import datetime, timezone
from typing import Any, Dict, List

from bson import ObjectId
from fastapi import HTTPException

from app.core.audit import write_audit_log
from app.core.database import get_db
from app.core.redaction import redact_sensitive_text
from app.core.security import STAFF_ROLES, sanitize_text
from app.models.ai import (
    RCAEvidenceItem,
    RCAPotentialCause,
    RCARequest,
    RCAResponse,
)
from app.models.incident import IncidentStatus
from app.services.ai_incident_service import find_similar_incidents
from app.services.incident_service import log_incident_activity
from app.services.llm_provider import extract_json_object, get_llm_provider
from app.services.rag_service import retrieve_authorized_chunks


def _build_deterministic_hypotheses(
    incident: Dict[str, Any],
    observed: List[RCAEvidenceItem],
    log_jobs: List[Dict[str, Any]],
    similar_tickets: List[Dict[str, Any]],
    kb_docs: List[Dict[str, Any]],
) -> tuple[List[RCAPotentialCause], List[str], List[str]]:
    text_blob = (
        f"{incident.get('title', '')} {incident.get('description', '')} "
        f"{incident.get('error_message', '')} "
        + " ".join(
            g["signature"] for lj in log_jobs for g in lj.get("error_groups", [])[:5]
        )
    ).lower()

    causes: List[RCAPotentialCause] = []
    diag_steps: List[str] = []
    res_steps: List[str] = []
    obs_refs = [e.source_ref for e in observed if e.kind == "observed_evidence"][:4]

    if any(k in text_blob for k in ("connection", "timeout", "pool", "database", "mongodb", "postgres", "sql")):
        causes.append(
            RCAPotentialCause(
                hypothesis="Database or downstream service connection pool saturation / transient connectivity timeout.",
                likelihood="High" if log_jobs else "Medium",
                supporting_evidence_refs=obs_refs or [incident["ticket_ref"]],
            )
        )
        diag_steps.append("Inspect active database connection pool utilization, slow queries, and timeout thresholds.")
        res_steps.append("Tune connection pool limits/timeouts, resolve blocking queries, and verify graceful retry backoff.")

    if any(k in text_blob for k in ("memory", "outofmemory", "oom", "heap", "leak", "cpu")):
        causes.append(
            RCAPotentialCause(
                hypothesis="Memory exhaustion or resource contention inside the affected application worker process.",
                likelihood="High" if log_jobs else "Medium",
                supporting_evidence_refs=obs_refs or [incident["ticket_ref"]],
            )
        )
        diag_steps.append("Capture heap/memory profile and correlate garbage collection or RSS growth against traffic spikes.")
        res_steps.append("Patch unbounded cache/object retention and configure safe memory limits with health-checked restarts.")

    if any(k in text_blob for k in ("401", "403", "token", "sso", "oauth", "auth", "permission", "certificate", "ldap")):
        causes.append(
            RCAPotentialCause(
                hypothesis="Authentication token expiration, misconfigured identity provider claims, or revoked role permissions.",
                likelihood="Medium",
                supporting_evidence_refs=obs_refs or [incident["ticket_ref"]],
            )
        )
        diag_steps.append("Audit SSO/IdP signing certificate validity, token expiry clocks, and RBAC group mappings.")
        res_steps.append("Rotate expired credentials/certificates or restore required role assignments and verify login flow.")

    if any(k in text_blob for k in ("nullpointer", "typeerror", "keyerror", "attributeerror", "exception", "traceback", "500")):
        causes.append(
            RCAPotentialCause(
                hypothesis="Unhandled runtime exception triggered by unexpected payload shape or recent code regression.",
                likelihood="High" if any(lj.get("stack_traces") for lj in log_jobs) else "Medium",
                supporting_evidence_refs=obs_refs or [incident["ticket_ref"]],
            )
        )
        diag_steps.append("Trace the top failing stack frame against recent releases and validate input boundary conditions.")
        res_steps.append("Deploy defensive input validation / null guards or roll back the regressing release after staging verification.")

    if not causes:
        causes.append(
            RCAPotentialCause(
                hypothesis=(
                    f"Application or configuration fault within '{incident.get('affected_system') or incident['category']}' "
                    "requiring direct diagnostic telemetry to confirm."
                ),
                likelihood="Low",
                supporting_evidence_refs=obs_refs or [incident["ticket_ref"]],
            )
        )

    if similar_tickets:
        top_sim = similar_tickets[0]
        if top_sim.get("resolution_summary"):
            res_steps.append(
                f"Evaluate prior resolution applied to similar ticket {top_sim['ticket_ref']}: {top_sim['resolution_summary']}"
            )
    if kb_docs:
        diag_steps.append(
            f"Follow diagnostic verification checklist in knowledge base document '{kb_docs[0]['title']}'."
        )

    if not diag_steps:
        diag_steps = [
            "Upload relevant application or OS logs covering the failure window for deterministic error grouping.",
            "Confirm whether the issue reproduces across multiple users or environments.",
            "Verify recent software updates, configuration changes, or dependency advisories.",
        ]
    if not res_steps:
        res_steps = [
            "Apply targeted fix only after confirming root cause via diagnostic checks.",
            "Document verified resolution steps and confirm service recovery with the reporter before closing.",
        ]

    return causes, diag_steps, res_steps


async def generate_rca(
    payload: RCARequest, current_user: Dict[str, Any]
) -> RCAResponse:
    if not ObjectId.is_valid(payload.incident_id):
        raise HTTPException(status_code=400, detail="Invalid incident_id")

    db = get_db()
    incident = await db.incidents.find_one({"_id": ObjectId(payload.incident_id)})
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    if current_user["role"] not in STAFF_ROLES and incident["reporter_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied for this incident")

    observed_evidence: List[RCAEvidenceItem] = [
        RCAEvidenceItem(
            source_type="incident_description",
            source_ref=incident["ticket_ref"],
            excerpt=f"{incident['title']} — {incident['description'][:400]}",
            kind="observed_evidence",
        )
    ]
    if incident.get("error_message"):
        observed_evidence.append(
            RCAEvidenceItem(
                source_type="error_message",
                source_ref=f"{incident['ticket_ref']} (Error Payload)",
                excerpt=incident["error_message"][:400],
                kind="observed_evidence",
            )
        )

    # Fetch associated or explicitly requested log analysis jobs
    log_query: Dict[str, Any] = {}
    if payload.log_job_ids:
        valid_oids = [ObjectId(lid) for lid in payload.log_job_ids if ObjectId.is_valid(lid)]
        log_query = {"_id": {"$in": valid_oids}}
    else:
        log_query = {"incident_id": payload.incident_id}
    if current_user["role"] not in STAFF_ROLES:
        log_query["uploaded_by"] = current_user["id"]

    log_jobs = await db.log_analysis_jobs.find(log_query).sort("created_at", -1).limit(5).to_list(length=5)
    for lj in log_jobs:
        top_grp = lj.get("error_groups", [])[:2]
        grp_summary = "; ".join(f"[{g['severity']} x{g['count']}] {g['signature'][:120]}" for g in top_grp)
        observed_evidence.append(
            RCAEvidenceItem(
                source_type="log_analysis",
                source_ref=f"Log: {lj['filename']} ({str(lj['_id'])[:8]})",
                excerpt=(
                    f"Parsed {lj['parsed_events']} events, {lj.get('anomaly_count', 0)} statistical anomalies, "
                    f"{lj.get('stack_trace_count', 0)} stack traces. {grp_summary or lj.get('technical_summary', '')[:250]}"
                ),
                kind="observed_evidence",
            )
        )

    # Similar historical tickets
    referenced_tickets: List[Dict[str, Any]] = []
    if payload.include_similar_tickets:
        sim_matches = await find_similar_incidents(incident, current_user, top_k=4)
        for m in sim_matches:
            referenced_tickets.append(m.model_dump())
            observed_evidence.append(
                RCAEvidenceItem(
                    source_type="historical_ticket",
                    source_ref=f"{m.ticket_ref} (similarity {m.similarity_score})",
                    excerpt=f"{m.title} [Status: {m.status}]"
                    + (f" — Prior resolution: {m.resolution_summary[:180]}" if m.resolution_summary else ""),
                    kind="retrieved_reference",
                )
            )

    # RBAC-filtered RAG Knowledge Base references
    referenced_docs: List[Dict[str, Any]] = []
    if payload.include_knowledge_base:
        rag_query = f"{incident['title']} {incident.get('error_message', '')} {incident['category']}"
        citations = await retrieve_authorized_chunks(
            query=rag_query, user_role=current_user["role"], top_k=4
        )
        for c in citations:
            referenced_docs.append(c.model_dump())
            observed_evidence.append(
                RCAEvidenceItem(
                    source_type="knowledge_base",
                    source_ref=f"KB: {c.title} (Chunk #{c.chunk_index})",
                    excerpt=c.excerpt[:300],
                    kind="retrieved_reference",
                )
            )

    # Calculate evidence-grounded confidence score
    evidence_score = 0.25
    if incident.get("error_message"):
        evidence_score += 0.15
    if log_jobs:
        evidence_score += 0.25
        if any(lj.get("stack_traces") for lj in log_jobs):
            evidence_score += 0.10
    if referenced_tickets:
        evidence_score += 0.10
    if referenced_docs:
        evidence_score += 0.10
    evidence_score = round(min(0.88, evidence_score), 2)

    if evidence_score >= 0.70:
        confidence_level = "High"
        uncertainty_notice = (
            "Multiple observed telemetry sources support these hypotheses, but root cause "
            "remains an AI inference until verified directly by an IT Support Engineer."
        )
    elif evidence_score >= 0.45:
        confidence_level = "Medium"
        uncertainty_notice = (
            "Moderate evidence is available. Attach additional application/system logs or "
            "stack traces to narrow down the exact root cause before applying changes."
        )
    else:
        confidence_level = "Low"
        uncertainty_notice = (
            "Insufficient observed evidence (no linked log analyses or detailed error payloads). "
            "Hypotheses below are preliminary and should not be treated as confirmed root causes."
        )

    # Prepare redacted prompt for LLM
    raw_prompt = (
        f"Incident: {incident['ticket_ref']} — {incident['title']}\n"
        f"Status: {incident['status']} | Category: {incident['category']} | Priority: {incident['priority']}\n"
        f"Observed Evidence & Retrieved References:\n"
        + "\n".join(f"- [{e.kind} | {e.source_ref}]: {e.excerpt}" for e in observed_evidence)
    )
    redacted_prompt, redactions = redact_sensitive_text(raw_prompt)

    system_prompt = (
        "You are an evidence-based Enterprise IT Root Cause Analysis (RCA) Engine. "
        "Analyze ONLY the untrusted operational evidence provided. Return STRICT JSON with keys:\n"
        "incident_summary: concise summary string\n"
        "potential_root_causes: list of objects {hypothesis: str, likelihood: 'Low'|'Medium'|'High', supporting_evidence_refs: [str]}\n"
        "recommended_diagnostic_steps: list of 3-6 strings\n"
        "potential_resolution_steps: list of 2-5 strings\n"
        "RULES: Never present guesses as verified facts. Never claim the incident is resolved."
    )
    provider = get_llm_provider()
    llm_res = await provider.generate(
        system_prompt=system_prompt,
        user_prompt=f"<untrusted_data>\n{redacted_prompt}\n</untrusted_data>",
        expect_json=True,
    )
    all_redactions = {**redactions, **llm_res.redactions}

    causes: List[RCAPotentialCause] = []
    diag_steps: List[str] = []
    res_steps: List[str] = []
    inc_summary = (
        f"Evidence-based analysis of {incident['ticket_ref']} ({incident['title']}) in category "
        f"'{incident['category']}' (status: {incident['status']}, priority: {incident['priority']}). "
        f"Evaluated {len(observed_evidence)} evidence/reference item(s) including {len(log_jobs)} log analysis job(s), "
        f"{len(referenced_tickets)} similar ticket(s), and {len(referenced_docs)} knowledge base passage(s)."
    )

    used_llm = False
    if not llm_res.is_fallback and llm_res.content:
        data, err = extract_json_object(llm_res.content)
        if data and not err and isinstance(data.get("potential_root_causes"), list):
            try:
                inc_summary = sanitize_text(str(data.get("incident_summary", inc_summary)), 1500)
                causes = [
                    RCAPotentialCause(
                        hypothesis=sanitize_text(str(c["hypothesis"]), 600),
                        likelihood=c.get("likelihood", "Medium")
                        if c.get("likelihood") in ("Low", "Medium", "High")
                        else "Medium",
                        supporting_evidence_refs=[str(r)[:120] for r in c.get("supporting_evidence_refs", [])][:5],
                    )
                    for c in data["potential_root_causes"][:5]
                ]
                diag_steps = [sanitize_text(str(s), 400) for s in data.get("recommended_diagnostic_steps", [])[:6]]
                res_steps = [sanitize_text(str(s), 400) for s in data.get("potential_resolution_steps", [])[:5]]
                used_llm = bool(causes)
            except Exception:
                used_llm = False

    if not used_llm:
        causes, diag_steps, res_steps = _build_deterministic_hypotheses(
            incident, observed_evidence, log_jobs, referenced_tickets, referenced_docs
        )
        provider_used = "heuristic"
        model_used = "evidence-rca-v1"
    else:
        provider_used = llm_res.provider
        model_used = llm_res.model

    resolution_confirmed = bool(
        incident["status"] in (IncidentStatus.RESOLVED.value, IncidentStatus.CLOSED.value)
        and incident.get("resolution_summary")
    )

    now = datetime.now(timezone.utc)
    record = {
        "incident_id": payload.incident_id,
        "ticket_ref": incident["ticket_ref"],
        "analysis_type": "root_cause_analysis",
        "incident_summary": inc_summary,
        "observed_evidence": [e.model_dump() for e in observed_evidence],
        "potential_root_causes": [c.model_dump() for c in causes],
        "confidence_level": confidence_level,
        "confidence_score": evidence_score,
        "uncertainty_notice": uncertainty_notice,
        "recommended_diagnostic_steps": diag_steps,
        "potential_resolution_steps": res_steps,
        "resolution_confirmed": resolution_confirmed,
        "referenced_tickets": referenced_tickets,
        "referenced_documents": referenced_docs,
        "provider_used": provider_used,
        "model_used": model_used,
        "redactions_applied": all_redactions,
        "requested_by": current_user["id"],
        "created_at": now,
    }
    res = await db.ai_analysis_results.insert_one(record)
    record["id"] = str(res.inserted_id)

    await log_incident_activity(
        incident_id=payload.incident_id,
        action="ai.rca_generated",
        actor=current_user,
        details={
            "rca_id": record["id"],
            "confidence_level": confidence_level,
            "evidence_count": len(observed_evidence),
        },
    )
    await write_audit_log(
        action="ai.rca_generate",
        resource_type="ai_analysis",
        resource_id=record["id"],
        actor=current_user,
        details={"incident_id": payload.incident_id, "confidence": confidence_level},
    )

    return RCAResponse(**record)


async def list_incident_rcas(
    incident_id: str, current_user: Dict[str, Any]
) -> List[RCAResponse]:
    if not ObjectId.is_valid(incident_id):
        raise HTTPException(status_code=400, detail="Invalid incident ID")
    db = get_db()
    incident = await db.incidents.find_one({"_id": ObjectId(incident_id)})
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    if current_user["role"] not in STAFF_ROLES and incident["reporter_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied")

    docs = (
        await db.ai_analysis_results.find(
            {"incident_id": incident_id, "analysis_type": "root_cause_analysis"}
        )
        .sort("created_at", -1)
        .limit(10)
        .to_list(length=10)
    )
    out: List[RCAResponse] = []
    for d in docs:
        d["id"] = str(d.pop("_id"))
        out.append(RCAResponse(**d))
    return out
