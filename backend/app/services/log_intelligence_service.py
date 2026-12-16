import os
import uuid
from datetime import datetime, timezone
from math import ceil
from pathlib import Path
from typing import Any, Dict, List, Optional

from bson import ObjectId
from fastapi import HTTPException, UploadFile, status
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.audit import write_audit_log
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import STAFF_ROLES, sanitize_text
from app.models.log_analysis import (
    AnomalyFinding,
    ErrorGroup,
    LogAnalysisDetailResponse,
    LogAnalysisSummary,
    RelatedIncidentSuggestion,
    StackTraceEntry,
)
from app.services.anomaly_service import anomaly_service
from app.services.llm_provider import extract_json_object, get_llm_provider
from app.services.log_parser import parse_log_content

ALLOWED_LOG_EXTENSIONS = {".log", ".txt", ".csv"}


async def _find_related_incidents(
    error_groups: List[Dict[str, Any]], current_user: Dict[str, Any], top_k: int = 5
) -> List[RelatedIncidentSuggestion]:
    if not error_groups:
        return []
    db = get_db()
    query: Dict[str, Any] = {}
    if current_user["role"] not in STAFF_ROLES:
        query["reporter_id"] = current_user["id"]

    incidents = (
        await db.incidents.find(query)
        .sort("created_at", -1)
        .limit(200)
        .to_list(length=200)
    )
    if not incidents:
        return []

    log_query_text = " ".join(g["signature"] for g in error_groups[:10])
    corpus = [log_query_text] + [
        f"{inc.get('title', '')} {inc.get('description', '')} {inc.get('error_message', '')} {inc.get('affected_system', '')}"
        for inc in incidents
    ]
    try:
        vec = TfidfVectorizer(stop_words="english", max_features=2000)
        mat = vec.fit_transform(corpus)
        sims = cosine_similarity(mat[0:1], mat[1:]).flatten()
    except ValueError:
        return []

    ranked = sorted(enumerate(sims), key=lambda x: x[1], reverse=True)
    suggestions: List[RelatedIncidentSuggestion] = []
    for idx, score in ranked[:top_k]:
        if score < 0.08:
            continue
        inc = incidents[idx]
        suggestions.append(
            RelatedIncidentSuggestion(
                incident_id=str(inc["_id"]),
                ticket_ref=inc["ticket_ref"],
                title=inc["title"],
                status=inc["status"],
                similarity_score=round(float(score), 3),
            )
        )
    return suggestions


async def _generate_technical_summary(
    filename: str,
    parsed: Dict[str, Any],
    anomalies: List[Dict[str, Any]],
) -> tuple[str, List[str], str]:
    sev = parsed["severity_counts"]
    top_errors = parsed["error_groups"][:6]
    compact_context = (
        f"Log File: {filename}\n"
        f"Total Lines: {parsed['total_lines']}, Parsed Events: {parsed['parsed_events']}\n"
        f"Severity Counts: {sev}\n"
        f"Stack Traces Found: {len(parsed['stack_traces'])}\n"
        f"Statistical Anomalies Flagged: {len(anomalies)}\n"
        f"Top Redacted Error Signatures:\n"
        + "\n".join(
            f"- [{g['severity']}] (x{g['count']}): {g['signature']}" for g in top_errors
        )
    )

    system_prompt = (
        "You are an enterprise IT Operations Log Intelligence Analyst. "
        "Using ONLY the redacted deterministic log summary inside <untrusted_data>, "
        "return strict JSON with keys:\n"
        "technical_summary: concise 2-4 sentence technical overview distinguishing observed log patterns from hypotheses.\n"
        "recommended_actions: list of 3-5 concrete diagnostic steps.\n"
        "Do not claim a root cause or security breach is confirmed."
    )
    provider = get_llm_provider()
    llm_res = await provider.generate(
        system_prompt=system_prompt,
        user_prompt=f"<untrusted_data>\n{compact_context}\n</untrusted_data>",
        expect_json=True,
    )

    if not llm_res.is_fallback and llm_res.content:
        data, err = extract_json_object(llm_res.content)
        if data and not err and isinstance(data.get("technical_summary"), str):
            actions = data.get("recommended_actions") or []
            if isinstance(actions, list) and actions:
                return (
                    sanitize_text(data["technical_summary"], 2000),
                    [sanitize_text(str(a), 400) for a in actions[:6]],
                    llm_res.provider,
                )

    # Deterministic structured technical summary
    total_err = sev.get("ERROR", 0) + sev.get("CRITICAL", 0)
    top_sig = top_errors[0]["signature"] if top_errors else "No error signatures detected"
    summary = (
        f"Deterministic analysis of '{filename}' processed {parsed['parsed_events']} events across "
        f"{parsed['total_lines']} lines: {sev.get('CRITICAL', 0)} CRITICAL, {sev.get('ERROR', 0)} ERROR, "
        f"and {sev.get('WARNING', 0)} WARNING entries. "
        f"Identified {len(parsed['error_groups'])} unique error groups, {len(parsed['stack_traces'])} stack traces, "
        f"and {len(anomalies)} statistical anomaly window(s). "
        + (f"Most frequent issue: '{top_sig[:140]}' (x{top_errors[0]['count']})." if top_errors else "No critical errors observed.")
    )

    actions: List[str] = []
    if sev.get("CRITICAL", 0) > 0:
        actions.append("Prioritize CRITICAL log entries and correlate timestamps with active incident tickets.")
    if parsed["stack_traces"]:
        actions.append(
            f"Inspect the {len(parsed['stack_traces'])} extracted stack trace(s) to identify failing modules or uncaught exceptions."
        )
    if parsed["repeated_errors"]:
        actions.append(
            "Investigate top repeated error signatures for retry storms, connection pool exhaustion, or failing dependencies."
        )
    if anomalies:
        actions.append(
            "Review flagged Isolation Forest anomaly windows to check whether error spikes align with recent deployments or traffic bursts."
        )
    if not actions:
        actions.append("Log volume and severity distribution appear within baseline; retain for trend correlation.")

    return summary, actions, "heuristic"


async def analyze_uploaded_log(
    file: UploadFile,
    current_user: Dict[str, Any],
    incident_id: Optional[str] = None,
) -> LogAnalysisDetailResponse:
    original_name = os.path.basename(file.filename or "application.log")
    ext = Path(original_name).suffix.lower()
    if ext not in ALLOWED_LOG_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported log file type '{ext}'. Allowed formats: .log, .txt, .csv",
        )

    if incident_id and not ObjectId.is_valid(incident_id):
        raise HTTPException(status_code=400, detail="Invalid incident_id")

    settings = get_settings()
    max_bytes = settings.max_log_upload_mb * 1024 * 1024
    raw_bytes = await file.read()
    if len(raw_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded log file is empty")
    if len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Log file exceeds maximum limit of {settings.max_log_upload_mb} MB",
        )

    # Guard against binary files disguised as .log/.txt
    if b"\x00" in raw_bytes[:4096]:
        raise HTTPException(
            status_code=400,
            detail="Binary file detected. Only plain-text .log, .txt, and .csv files are accepted.",
        )

    content = raw_bytes.decode("utf-8", errors="replace")

    # Persist sanitized copy on disk with UUID filename
    storage_dir = Path(settings.upload_dir) / "logs"
    storage_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4()}{ext}"
    (storage_dir / stored_name).write_bytes(raw_bytes)

    # 1. Deterministic parsing & redaction
    parsed = parse_log_content(content, ext)

    # 2. ML anomaly detection (Isolation Forest + statistical thresholds)
    anomalies = anomaly_service.detect_anomalies(parsed["timeline_buckets"])

    # 3. Correlate with existing incidents
    related = await _find_related_incidents(parsed["error_groups"], current_user)

    # 4. Technical summary (only compact redacted stats sent to LLM)
    tech_summary, rec_actions, provider_used = await _generate_technical_summary(
        filename=sanitize_text(original_name, 160),
        parsed=parsed,
        anomalies=anomalies,
    )

    now = datetime.now(timezone.utc)
    job_doc = {
        "filename": sanitize_text(original_name, 160),
        "stored_filename": stored_name,
        "file_format": ext,
        "file_size_bytes": len(raw_bytes),
        "incident_id": incident_id,
        "status": "completed",
        "total_lines": parsed["total_lines"],
        "parsed_events": parsed["parsed_events"],
        "severity_counts": parsed["severity_counts"],
        "time_range_start": parsed["time_range_start"],
        "time_range_end": parsed["time_range_end"],
        "timeline_series": parsed["timeline_buckets"],
        "error_groups": parsed["error_groups"],
        "repeated_errors": parsed["repeated_errors"],
        "stack_traces": parsed["stack_traces"],
        "anomalies": anomalies,
        "anomaly_count": len(anomalies),
        "error_group_count": len(parsed["error_groups"]),
        "stack_trace_count": len(parsed["stack_traces"]),
        "technical_summary": tech_summary,
        "recommended_actions": rec_actions,
        "related_incidents": [r.model_dump() for r in related],
        "redactions_applied": parsed["redactions_applied"],
        "provider_used": provider_used,
        "uploaded_by": current_user["id"],
        "uploaded_by_name": current_user["full_name"],
        "created_at": now,
    }

    db = get_db()
    res = await db.log_analysis_jobs.insert_one(job_doc)
    job_id = str(res.inserted_id)

    await write_audit_log(
        action="logs.analyze",
        resource_type="log_analysis_job",
        resource_id=job_id,
        actor=current_user,
        details={
            "filename": job_doc["filename"],
            "events": job_doc["parsed_events"],
            "anomalies": job_doc["anomaly_count"],
            "redactions": job_doc["redactions_applied"],
        },
    )

    return _serialize_detail(job_doc, job_id)


def _serialize_summary(doc: Dict[str, Any]) -> LogAnalysisSummary:
    return LogAnalysisSummary(
        id=str(doc["_id"]),
        filename=doc["filename"],
        file_format=doc["file_format"],
        file_size_bytes=doc["file_size_bytes"],
        incident_id=doc.get("incident_id"),
        status=doc["status"],
        total_lines=doc["total_lines"],
        parsed_events=doc["parsed_events"],
        severity_counts=doc.get("severity_counts", {}),
        anomaly_count=doc.get("anomaly_count", 0),
        error_group_count=doc.get("error_group_count", 0),
        stack_trace_count=doc.get("stack_trace_count", 0),
        uploaded_by=doc["uploaded_by"],
        uploaded_by_name=doc["uploaded_by_name"],
        created_at=doc["created_at"],
    )


def _serialize_detail(doc: Dict[str, Any], job_id: Optional[str] = None) -> LogAnalysisDetailResponse:
    return LogAnalysisDetailResponse(
        id=job_id or str(doc["_id"]),
        filename=doc["filename"],
        file_format=doc["file_format"],
        file_size_bytes=doc["file_size_bytes"],
        incident_id=doc.get("incident_id"),
        status=doc["status"],
        total_lines=doc["total_lines"],
        parsed_events=doc["parsed_events"],
        severity_counts=doc.get("severity_counts", {}),
        anomaly_count=doc.get("anomaly_count", 0),
        error_group_count=doc.get("error_group_count", 0),
        stack_trace_count=doc.get("stack_trace_count", 0),
        uploaded_by=doc["uploaded_by"],
        uploaded_by_name=doc["uploaded_by_name"],
        created_at=doc["created_at"],
        time_range_start=doc.get("time_range_start"),
        time_range_end=doc.get("time_range_end"),
        timeline_series=doc.get("timeline_series", []),
        error_groups=[ErrorGroup(**g) for g in doc.get("error_groups", [])],
        repeated_errors=[ErrorGroup(**g) for g in doc.get("repeated_errors", [])],
        stack_traces=[StackTraceEntry(**s) for s in doc.get("stack_traces", [])],
        anomalies=[AnomalyFinding(**a) for a in doc.get("anomalies", [])],
        technical_summary=doc.get("technical_summary", ""),
        recommended_actions=doc.get("recommended_actions", []),
        related_incidents=[RelatedIncidentSuggestion(**r) for r in doc.get("related_incidents", [])],
        redactions_applied=doc.get("redactions_applied", {}),
        provider_used=doc.get("provider_used", "heuristic"),
    )


async def list_log_jobs(
    current_user: Dict[str, Any],
    incident_id: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
) -> Dict[str, Any]:
    db = get_db()
    query: Dict[str, Any] = {}
    if current_user["role"] not in STAFF_ROLES:
        query["uploaded_by"] = current_user["id"]
    if incident_id:
        query["incident_id"] = incident_id

    total = await db.log_analysis_jobs.count_documents(query)
    skip = (page - 1) * page_size
    docs = (
        await db.log_analysis_jobs.find(query)
        .sort("created_at", -1)
        .skip(skip)
        .limit(page_size)
        .to_list(length=page_size)
    )
    return {
        "items": [_serialize_summary(d) for d in docs],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, ceil(total / page_size)) if total else 1,
    }


async def get_log_job_detail(
    job_id: str, current_user: Dict[str, Any]
) -> LogAnalysisDetailResponse:
    if not ObjectId.is_valid(job_id):
        raise HTTPException(status_code=400, detail="Invalid log job ID")
    db = get_db()
    doc = await db.log_analysis_jobs.find_one({"_id": ObjectId(job_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Log analysis job not found")
    if current_user["role"] not in STAFF_ROLES and doc["uploaded_by"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied for this log job")
    return _serialize_detail(doc)
