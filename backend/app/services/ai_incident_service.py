from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from bson import ObjectId
from fastapi import HTTPException, status
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.audit import write_audit_log
from app.core.database import get_db
from app.core.redaction import redact_sensitive_text
from app.core.security import STAFF_ROLES, sanitize_text
from app.models.ai import (
    IncidentAIAnalysisResponse,
    IncidentClassificationOutput,
    ReviewRecommendationRequest,
    SimilarIncidentMatch,
)
from app.models.incident import (
    IncidentCategory,
    IncidentPriority,
    IncidentSeverity,
    SLA_HOURS_BY_PRIORITY,
)
from app.services.incident_service import log_incident_activity
from app.services.llm_provider import extract_json_object, get_llm_provider

CATEGORY_RULES = [
    (
        IncidentCategory.ACCOUNT_ACCESS,
        "Identity & Access Management",
        ["login", "password", "sso", "mfa", "locked out", "permission", "401", "403", "oauth", "ldap", "active directory", "token expired"],
        [
            "Verify user account status and lockout state in the identity provider.",
            "Inspect SSO/OAuth authentication logs for token or certificate expiration.",
            "Confirm role and group memberships required for the target application.",
            "Test sign-in in a clean browser session after clearing cached credentials.",
        ],
    ),
    (
        IncidentCategory.APPLICATION_ERRORS,
        "Application Reliability Team",
        ["exception", "stack trace", "500", "502", "503", "nullpointer", "timeout", "crash", "memory leak", "outofmemory", "unhandled", "database connection", "api error", "traceback"],
        [
            "Review application error logs around the incident timestamp and isolate the primary stack trace.",
            "Verify downstream dependency health (database connection pool, cache, queue, third-party APIs).",
            "Check recent application deployments or configuration changes.",
            "Reproduce the error in staging or capture heap/thread diagnostics before restarting workers.",
        ],
    ),
    (
        IncidentCategory.INSTALLATION_ISSUES,
        "Endpoint & Packaging Engineering",
        ["install", "installer", "msi", "setup failed", "package", "dependency", "upgrade failed", "winget", "pip", "npm", "rollback", "deployment package"],
        [
            "Capture the exact installer exit code and setup log file.",
            "Verify prerequisites, OS architecture compatibility, and required runtime libraries.",
            "Check local permissions, disk space, and endpoint security quarantine logs.",
            "Retry installation from a verified clean package checksum.",
        ],
    ),
    (
        IncidentCategory.OPERATING_SYSTEM,
        "OS & Systems Engineering",
        ["bsod", "kernel", "windows update", "linux", "systemd", "boot", "registry", "driver", "blue screen", "cpu 100", "disk full", "file system", "os patch"],
        [
            "Inspect Windows Event Viewer / systemd journal for critical OS errors prior to failure.",
            "Check disk space utilization, memory pressure, and recent OS patches or driver updates.",
            "Run system file integrity verification (sfc /scannow or fsck as appropriate).",
            "Test rollback of the most recent OS update or faulty driver if reproducible.",
        ],
    ),
    (
        IncidentCategory.HARDWARE,
        "Hardware & Workplace Support",
        ["laptop", "battery", "monitor", "keyboard", "dock", "usb", "overheating", "fan", "ssd", "hard drive", "printer", "headset", "webcam", "power adapter"],
        [
            "Run built-in hardware diagnostics (BIOS/UEFI self-test, SMART disk health, thermal sensors).",
            "Isolate peripherals by testing without docking stations or external hubs.",
            "Verify firmware versions and power adapter specifications.",
            "Arrange loaner hardware or vendor RMA if physical component failure is confirmed.",
        ],
    ),
    (
        IncidentCategory.SOFTWARE,
        "Workplace Software Support",
        ["excel", "outlook", "slack", "teams", "zoom", "browser", "chrome", "office", "plugin", "license", "sync", "pdf", "vpn client", "jira"],
        [
            "Verify application version, license assignment, and available updates.",
            "Clear local application cache and test in safe/add-in-disabled mode.",
            "Confirm whether the issue impacts a single workstation or multiple users.",
            "Repair or reinstall the client application if local profile corruption is detected.",
        ],
    ),
]


def _deterministic_classify(
    title: str, description: str, error_message: str, affected_system: str
) -> IncidentClassificationOutput:
    combined = f"{title} {description} {error_message} {affected_system}".lower()

    best_cat = IncidentCategory.OTHER
    best_group = "Tier-1 IT Service Desk"
    best_steps = [
        "Confirm reproduction steps, affected users, and exact error messages with the reporter.",
        "Collect relevant application or system logs covering the time window of the incident.",
        "Search internal knowledge base articles and resolved incidents for matching symptoms.",
        "Escalate with diagnostic findings if Tier-1 remediation does not restore service.",
    ]
    best_hits = 0

    for cat, group, keywords, steps in CATEGORY_RULES:
        hits = sum(1 for kw in keywords if kw in combined)
        if hits > best_hits:
            best_hits = hits
            best_cat = cat
            best_group = group
            best_steps = steps

    critical_terms = ["outage", "production down", "all users", "data loss", "ransomware", "breach", "sev-1", "cannot login anywhere", "p0", "system down", "crash loop", "outofmemory"]
    high_terms = ["blocking", "cannot work", "500", "503", "database", "payment", "deadline", "multiple users", "sso", "bsod", "timeout", "corrupt"]
    low_terms = ["question", "how to", "minor", "cosmetic", "request", "feature", "slow occasionally"]

    if any(t in combined for t in critical_terms):
        priority = IncidentPriority.CRITICAL
        severity = IncidentSeverity.SEV1
    elif any(t in combined for t in high_terms):
        priority = IncidentPriority.HIGH
        severity = IncidentSeverity.SEV2
    elif any(t in combined for t in low_terms):
        priority = IncidentPriority.LOW
        severity = IncidentSeverity.SEV4
    else:
        priority = IncidentPriority.MEDIUM
        severity = IncidentSeverity.SEV3

    confidence = min(0.88, 0.55 + (best_hits * 0.08)) if best_hits > 0 else 0.48
    sys_note = f" affecting {affected_system}" if affected_system else ""
    summary = (
        f"Incident classified as {best_cat.value}{sys_note}. "
        f"Reported issue: {title.strip()}. Recommended initial triage by {best_group} "
        f"with suggested priority {priority.value} ({severity.value})."
    )
    rationale = (
        f"Deterministic keyword and impact analysis matched {best_hits} domain indicator(s) for "
        f"'{best_cat.value}' and evaluated operational impact signals to suggest '{priority.value}' priority. "
        "Review and confirm before applying changes to the ticket."
    )

    return IncidentClassificationOutput(
        suggested_category=best_cat,
        suggested_priority=priority,
        suggested_severity=severity,
        suggested_assignment_group=best_group,
        summary=summary,
        troubleshooting_steps=best_steps,
        confidence_score=round(confidence, 2),
        rationale=rationale,
    )


async def find_similar_incidents(
    target_doc: Dict[str, Any], current_user: Dict[str, Any], top_k: int = 5
) -> List[SimilarIncidentMatch]:
    db = get_db()
    query: Dict[str, Any] = {"_id": {"$ne": target_doc["_id"]}}
    if current_user["role"] not in STAFF_ROLES:
        query["reporter_id"] = current_user["id"]

    candidates = (
        await db.incidents.find(query)
        .sort("created_at", -1)
        .limit(250)
        .to_list(length=250)
    )
    if not candidates:
        return []

    def _doc_text(d: Dict[str, Any]) -> str:
        return " ".join(
            [
                d.get("title", ""),
                d.get("description", ""),
                d.get("error_message", ""),
                d.get("affected_system", ""),
                d.get("category", ""),
            ]
        ).strip()

    target_text = _doc_text(target_doc)
    corpus = [target_text] + [_doc_text(c) for c in candidates]
    if not target_text or all(not t for t in corpus[1:]):
        return []

    try:
        vectorizer = TfidfVectorizer(stop_words="english", max_features=2000)
        tfidf = vectorizer.fit_transform(corpus)
        sims = cosine_similarity(tfidf[0:1], tfidf[1:]).flatten()
    except ValueError:
        return []

    ranked = sorted(enumerate(sims), key=lambda pair: pair[1], reverse=True)
    matches: List[SimilarIncidentMatch] = []
    for idx, score in ranked[:top_k]:
        if score < 0.08:
            continue
        c = candidates[idx]
        matches.append(
            SimilarIncidentMatch(
                incident_id=str(c["_id"]),
                ticket_ref=c["ticket_ref"],
                title=c["title"],
                status=c["status"],
                category=c["category"],
                similarity_score=round(float(score), 3),
                resolution_summary=c.get("resolution_summary"),
            )
        )
    return matches


async def analyze_incident(
    incident_id: str, current_user: Dict[str, Any]
) -> IncidentAIAnalysisResponse:
    if not ObjectId.is_valid(incident_id):
        raise HTTPException(status_code=400, detail="Invalid incident ID")

    db = get_db()
    doc = await db.incidents.find_one({"_id": ObjectId(incident_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Incident not found")
    if current_user["role"] not in STAFF_ROLES and doc["reporter_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied for this incident")

    similar = await find_similar_incidents(doc, current_user, top_k=5)

    raw_context = (
        f"Title: {doc['title']}\n"
        f"Current Category: {doc['category']}\n"
        f"Current Priority: {doc['priority']}\n"
        f"Affected System: {doc.get('affected_system', 'Not specified')}\n"
        f"Description: {doc['description']}\n"
        f"Error Message: {doc.get('error_message', 'None')}\n"
    )
    redacted_context, redaction_counts = redact_sensitive_text(raw_context)

    system_prompt = (
        "You are an enterprise IT Operations Incident Triage AI. "
        "Analyze the untrusted incident payload and return STRICT JSON matching these keys:\n"
        "suggested_category: one of ['Software','Hardware','Application Errors','Operating System','Account Access','Installation Issues','Other IT Support']\n"
        "suggested_priority: one of ['Low','Medium','High','Critical']\n"
        "suggested_severity: one of ['Sev-4','Sev-3','Sev-2','Sev-1']\n"
        "suggested_assignment_group: string\n"
        "summary: concise technical summary string\n"
        "troubleshooting_steps: list of 3-6 actionable strings\n"
        "confidence_score: float between 0 and 1\n"
        "rationale: concise explanation grounded strictly in provided ticket text."
    )
    user_prompt = f"<untrusted_data>\n{redacted_context}\n</untrusted_data>"

    provider = get_llm_provider()
    llm_result = await provider.generate(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        expect_json=True,
    )
    all_redactions = {**redaction_counts, **llm_result.redactions}

    parsed_output: IncidentClassificationOutput | None = None
    if not llm_result.is_fallback and llm_result.content:
        data, err = extract_json_object(llm_result.content)
        if data and not err:
            try:
                parsed_output = IncidentClassificationOutput(**data)
            except Exception:
                parsed_output = None

    if parsed_output is None:
        parsed_output = _deterministic_classify(
            title=doc["title"],
            description=doc["description"],
            error_message=doc.get("error_message", ""),
            affected_system=doc.get("affected_system", ""),
        )
        provider_used = "heuristic" if llm_result.is_fallback else f"{llm_result.provider} (validated-fallback)"
        model_used = "deterministic-rules-v1"
    else:
        provider_used = llm_result.provider
        model_used = llm_result.model

    now = datetime.now(timezone.utc)
    record = {
        "incident_id": incident_id,
        "ticket_ref": doc["ticket_ref"],
        "analysis_type": "incident_triage",
        "review_status": "pending_review",
        "suggested_category": parsed_output.suggested_category.value,
        "suggested_priority": parsed_output.suggested_priority.value,
        "suggested_severity": parsed_output.suggested_severity.value,
        "suggested_assignment_group": sanitize_text(parsed_output.suggested_assignment_group, 120),
        "summary": sanitize_text(parsed_output.summary, 1500),
        "troubleshooting_steps": [sanitize_text(s, 500) for s in parsed_output.troubleshooting_steps],
        "similar_incidents": [s.model_dump() for s in similar],
        "confidence_score": parsed_output.confidence_score,
        "rationale": sanitize_text(parsed_output.rationale, 1500),
        "provider_used": provider_used,
        "model_used": model_used,
        "redactions_applied": all_redactions,
        "applied_fields": [],
        "reviewed_by": None,
        "reviewed_at": None,
        "requested_by": current_user["id"],
        "created_at": now,
    }
    res = await db.ai_analysis_results.insert_one(record)
    record["id"] = str(res.inserted_id)

    await log_incident_activity(
        incident_id=incident_id,
        action="ai.triage_generated",
        actor=current_user,
        details={
            "analysis_id": record["id"],
            "suggested_category": record["suggested_category"],
            "suggested_priority": record["suggested_priority"],
            "provider": provider_used,
            "note": "Recommendations awaiting human review; ticket fields unchanged.",
        },
    )
    await write_audit_log(
        action="ai.incident_analyze",
        resource_type="ai_analysis",
        resource_id=record["id"],
        actor=current_user,
        details={"incident_id": incident_id, "provider": provider_used},
    )

    return IncidentAIAnalysisResponse(**record)


async def list_incident_analyses(
    incident_id: str, current_user: Dict[str, Any]
) -> List[IncidentAIAnalysisResponse]:
    if not ObjectId.is_valid(incident_id):
        raise HTTPException(status_code=400, detail="Invalid incident ID")
    db = get_db()
    doc = await db.incidents.find_one({"_id": ObjectId(incident_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Incident not found")
    if current_user["role"] not in STAFF_ROLES and doc["reporter_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied")

    rows = (
        await db.ai_analysis_results.find(
            {"incident_id": incident_id, "analysis_type": "incident_triage"}
        )
        .sort("created_at", -1)
        .limit(20)
        .to_list(length=20)
    )
    results = []
    for r in rows:
        r["id"] = str(r.pop("_id"))
        results.append(IncidentAIAnalysisResponse(**r))
    return results


async def review_ai_recommendation(
    analysis_id: str,
    payload: ReviewRecommendationRequest,
    current_user: Dict[str, Any],
) -> IncidentAIAnalysisResponse:
    if current_user["role"] not in STAFF_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only IT Support Engineers or Administrators can review and apply AI recommendations",
        )
    if not ObjectId.is_valid(analysis_id):
        raise HTTPException(status_code=400, detail="Invalid analysis ID")

    db = get_db()
    analysis = await db.ai_analysis_results.find_one({"_id": ObjectId(analysis_id)})
    if not analysis or analysis.get("analysis_type") != "incident_triage":
        raise HTTPException(status_code=404, detail="AI triage analysis not found")

    incident = await db.incidents.find_one({"_id": ObjectId(analysis["incident_id"])})
    if not incident:
        raise HTTPException(status_code=404, detail="Associated incident not found")

    now = datetime.now(timezone.utc)
    applied_fields: List[str] = []

    if payload.decision == "reject":
        review_status = "rejected"
    else:
        ticket_updates: Dict[str, Any] = {"updated_at": now}
        if payload.accept_category:
            ticket_updates["category"] = analysis["suggested_category"]
            applied_fields.append("category")
        if payload.accept_priority:
            ticket_updates["priority"] = analysis["suggested_priority"]
            sla_hours = SLA_HOURS_BY_PRIORITY.get(analysis["suggested_priority"], 24)
            created = incident["created_at"]
            if created.tzinfo is None:
                created = created.replace(tzinfo=timezone.utc)
            ticket_updates["sla_due_at"] = created + timedelta(hours=sla_hours)
            applied_fields.append("priority")
        if payload.accept_severity:
            ticket_updates["severity"] = analysis["suggested_severity"]
            applied_fields.append("severity")

        if applied_fields:
            await db.incidents.update_one(
                {"_id": incident["_id"]}, {"$set": ticket_updates}
            )
            review_status = (
                "accepted" if len(applied_fields) == 3 else "partially_accepted"
            )
        else:
            review_status = "rejected"

    await db.ai_analysis_results.update_one(
        {"_id": analysis["_id"]},
        {
            "$set": {
                "review_status": review_status,
                "applied_fields": applied_fields,
                "reviewed_by": current_user["full_name"],
                "reviewed_at": now,
                "review_notes": sanitize_text(payload.notes, 1000),
            }
        },
    )

    await log_incident_activity(
        incident_id=analysis["incident_id"],
        action=f"ai.recommendation_{review_status}",
        actor=current_user,
        details={
            "analysis_id": analysis_id,
            "applied_fields": applied_fields,
            "notes": sanitize_text(payload.notes, 400),
        },
    )
    await write_audit_log(
        action="ai.recommendation_review",
        resource_type="ai_analysis",
        resource_id=analysis_id,
        actor=current_user,
        details={"decision": review_status, "applied_fields": applied_fields},
    )

    updated = await db.ai_analysis_results.find_one({"_id": analysis["_id"]})
    updated["id"] = str(updated.pop("_id"))
    return IncidentAIAnalysisResponse(**updated)
