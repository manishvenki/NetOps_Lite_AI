import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from bson import ObjectId

from app.core.audit import write_audit_log
from app.core.database import get_db
from app.core.redaction import redact_sensitive_text
from app.core.security import STAFF_ROLES, sanitize_text
from app.models.copilot import CopilotChatRequest, CopilotChatResponse, ToolExecutionRecord
from app.models.incident import IncidentStatus
from app.services.incident_service import compute_sla_breached
from app.services.llm_provider import get_llm_provider
from app.services.rag_service import retrieve_authorized_chunks

DESTRUCTIVE_PATTERNS = re.compile(
    r"\b(delete all|drop database|drop collection|rm -rf|shutdown server|wipe|truncate|destroy|"
    r"close all tickets|reassign all|modify database|execute shell|run bash|run powershell)\b",
    re.IGNORECASE,
)

TICKET_REF_RE = re.compile(r"\bINC-\d{4}-\d{4}\b", re.IGNORECASE)


def _rbac_incident_filter(current_user: Dict[str, Any]) -> Dict[str, Any]:
    if current_user["role"] in STAFF_ROLES:
        return {}
    return {"reporter_id": current_user["id"]}


async def _tool_monthly_common_incidents(current_user: Dict[str, Any]) -> Dict[str, Any]:
    db = get_db()
    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    match = {**_rbac_incident_filter(current_user), "created_at": {"$gte": month_start}}

    pipeline = [
        {"$match": match},
        {"$group": {"_id": "$category", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
    ]
    rows = await db.incidents.aggregate(pipeline).to_list(length=20)
    total_month = sum(r["count"] for r in rows)
    return {
        "month": now.strftime("%Y-%m"),
        "total_this_month": total_month,
        "categories": [{"category": r["_id"], "count": r["count"]} for r in rows],
    }


async def _tool_sla_breached(current_user: Dict[str, Any]) -> List[Dict[str, Any]]:
    db = get_db()
    base = _rbac_incident_filter(current_user)
    docs = await db.incidents.find(base).sort("sla_due_at", 1).limit(200).to_list(length=200)
    breached = []
    for d in docs:
        if compute_sla_breached(d):
            breached.append(
                {
                    "id": str(d["_id"]),
                    "ticket_ref": d["ticket_ref"],
                    "title": d["title"],
                    "priority": d["priority"],
                    "status": d["status"],
                    "assignee_name": d.get("assignee_name") or "Unassigned",
                    "sla_due_at": d["sla_due_at"].isoformat(),
                }
            )
    return breached[:15]


async def _tool_unresolved_summary(current_user: Dict[str, Any]) -> Dict[str, Any]:
    db = get_db()
    base = {
        **_rbac_incident_filter(current_user),
        "status": {"$nin": [IncidentStatus.RESOLVED.value, IncidentStatus.CLOSED.value]},
    }
    docs = await db.incidents.find(base).sort("created_at", -1).limit(100).to_list(length=100)
    by_priority: Dict[str, int] = {}
    by_status: Dict[str, int] = {}
    for d in docs:
        by_priority[d["priority"]] = by_priority.get(d["priority"], 0) + 1
        by_status[d["status"]] = by_status.get(d["status"], 0) + 1
    top_items = [
        {
            "id": str(d["_id"]),
            "ticket_ref": d["ticket_ref"],
            "title": d["title"],
            "priority": d["priority"],
            "status": d["status"],
            "category": d["category"],
            "sla_breached": compute_sla_breached(d),
        }
        for d in docs[:10]
    ]
    return {
        "total_unresolved": len(docs),
        "by_priority": by_priority,
        "by_status": by_status,
        "top_unresolved": top_items,
    }


async def _tool_lookup_incident(
    current_user: Dict[str, Any],
    incident_id: Optional[str] = None,
    ticket_ref: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    db = get_db()
    query: Dict[str, Any] = _rbac_incident_filter(current_user)
    if incident_id and ObjectId.is_valid(incident_id):
        query["_id"] = ObjectId(incident_id)
    elif ticket_ref:
        query["ticket_ref"] = ticket_ref.upper()
    else:
        return None
    doc = await db.incidents.find_one(query)
    if not doc:
        return None
    return {
        "id": str(doc["_id"]),
        "ticket_ref": doc["ticket_ref"],
        "title": doc["title"],
        "description": doc["description"][:600],
        "category": doc["category"],
        "priority": doc["priority"],
        "severity": doc["severity"],
        "status": doc["status"],
        "affected_system": doc.get("affected_system", ""),
        "error_message": doc.get("error_message", "")[:400],
        "assignee_name": doc.get("assignee_name") or "Unassigned",
        "sla_breached": compute_sla_breached(doc),
        "resolution_summary": doc.get("resolution_summary"),
    }


async def _tool_similar_resolved(
    query_text: str, current_user: Dict[str, Any]
) -> List[Dict[str, Any]]:
    db = get_db()
    base = {
        **_rbac_incident_filter(current_user),
        "status": {"$in": [IncidentStatus.RESOLVED.value, IncidentStatus.CLOSED.value]},
    }
    docs = await db.incidents.find(base).sort("resolved_at", -1).limit(100).to_list(length=100)
    if not docs:
        return []
    terms = set(re.findall(r"[a-z0-9]{3,}", query_text.lower()))
    scored = []
    for d in docs:
        hay = f"{d['title']} {d['description']} {d.get('error_message', '')} {d.get('category', '')}".lower()
        hay_terms = set(re.findall(r"[a-z0-9]{3,}", hay))
        overlap = len(terms & hay_terms) / max(1, len(terms)) if terms else 0.0
        scored.append((overlap, d))
    scored.sort(key=lambda x: x[0], reverse=True)
    results = []
    for score, d in scored[:5]:
        if score == 0 and len(results) >= 3:
            break
        results.append(
            {
                "id": str(d["_id"]),
                "ticket_ref": d["ticket_ref"],
                "title": d["title"],
                "category": d["category"],
                "status": d["status"],
                "resolution_summary": d.get("resolution_summary") or "Resolved (no summary recorded)",
            }
        )
    return results


async def handle_copilot_chat(
    payload: CopilotChatRequest, current_user: Dict[str, Any]
) -> CopilotChatResponse:
    user_msg = sanitize_text(payload.message, 2000)
    now = datetime.now(timezone.utc)

    # Safety guardrail: refuse destructive or unauthorized write operations
    if DESTRUCTIVE_PATTERNS.search(user_msg):
        await write_audit_log(
            action="copilot.blocked_destructive_request",
            resource_type="copilot",
            actor=current_user,
            details={"message_preview": user_msg[:150]},
        )
        return CopilotChatResponse(
            answer=(
                "I cannot execute destructive system commands, run shell scripts, or modify/delete "
                "records autonomously. NetOps Lite AI Copilot operates strictly through authorized "
                "read-only intelligence tools. To modify tickets or users, please use the audited "
                "application controls directly with appropriate role approval."
            ),
            tools_invoked=[],
            provider_used="safety-guard",
            model_used="policy-v1",
            safety_notice="Blocked potentially destructive or unauthorized mutating request.",
            timestamp=now,
        )

    lower = user_msg.lower()
    tools_invoked: List[ToolExecutionRecord] = []
    tool_outputs: Dict[str, Any] = {}
    referenced_incidents: List[Dict[str, Any]] = []
    referenced_documents: List[Dict[str, Any]] = []

    # Controlled tool routing based on user intent
    ref_match = TICKET_REF_RE.search(user_msg)
    if payload.incident_id or ref_match:
        inc = await _tool_lookup_incident(
            current_user=current_user,
            incident_id=payload.incident_id,
            ticket_ref=ref_match.group(0) if ref_match else None,
        )
        if inc:
            tool_outputs["incident_detail"] = inc
            referenced_incidents.append(inc)
            tools_invoked.append(
                ToolExecutionRecord(
                    tool_name="lookup_incident",
                    summary=f"Loaded authorized incident {inc['ticket_ref']}",
                    record_count=1,
                )
            )

    if any(k in lower for k in ("common", "most frequent", "this month", "trend", "top category", "breakdown")):
        monthly = await _tool_monthly_common_incidents(current_user)
        tool_outputs["monthly_common_incidents"] = monthly
        tools_invoked.append(
            ToolExecutionRecord(
                tool_name="get_monthly_incident_stats",
                summary=f"Aggregated {monthly['total_this_month']} incidents for {monthly['month']}",
                record_count=monthly["total_this_month"],
            )
        )

    if any(k in lower for k in ("sla", "exceeded", "breach", "overdue")):
        breached = await _tool_sla_breached(current_user)
        tool_outputs["sla_breached_incidents"] = breached
        referenced_incidents.extend(breached[:5])
        tools_invoked.append(
            ToolExecutionRecord(
                tool_name="get_sla_breached_incidents",
                summary=f"Found {len(breached)} SLA-breached incident(s)",
                record_count=len(breached),
            )
        )

    if any(k in lower for k in ("unresolved", "open ticket", "open incident", "pending", "backlog", "queue")):
        unresolved = await _tool_unresolved_summary(current_user)
        tool_outputs["unresolved_summary"] = unresolved
        referenced_incidents.extend(unresolved["top_unresolved"][:5])
        tools_invoked.append(
            ToolExecutionRecord(
                tool_name="get_unresolved_summary",
                summary=f"Retrieved {unresolved['total_unresolved']} unresolved incident(s)",
                record_count=unresolved["total_unresolved"],
            )
        )

    if any(k in lower for k in ("similar", "resolved", "previous", "before", "history")):
        sim_query = (
            f"{tool_outputs['incident_detail']['title']} {tool_outputs['incident_detail'].get('error_message', '')}"
            if "incident_detail" in tool_outputs
            else user_msg
        )
        similar = await _tool_similar_resolved(sim_query, current_user)
        tool_outputs["similar_resolved_tickets"] = similar
        referenced_incidents.extend(similar[:5])
        tools_invoked.append(
            ToolExecutionRecord(
                tool_name="find_similar_resolved_tickets",
                summary=f"Matched {len(similar)} historical resolved ticket(s)",
                record_count=len(similar),
            )
        )

    if any(k in lower for k in ("troubleshoot", "how", "fix", "explain", "error", "guide", "runbook", "resolve")) or not tools_invoked:
        kb_query = (
            f"{user_msg} {tool_outputs['incident_detail']['title']}"
            if "incident_detail" in tool_outputs
            else user_msg
        )
        citations = await retrieve_authorized_chunks(
            query=kb_query, user_role=current_user["role"], top_k=4
        )
        if citations:
            referenced_documents = [c.model_dump() for c in citations]
            tool_outputs["knowledge_base_excerpts"] = referenced_documents
            tools_invoked.append(
                ToolExecutionRecord(
                    tool_name="search_knowledge_base",
                    summary=f"Retrieved {len(citations)} authorized KB passage(s)",
                    record_count=len(citations),
                )
            )
        elif not tools_invoked:
            # Default operational snapshot so Copilot always uses real authorized data
            unresolved = await _tool_unresolved_summary(current_user)
            tool_outputs["unresolved_summary"] = unresolved
            tools_invoked.append(
                ToolExecutionRecord(
                    tool_name="get_unresolved_summary",
                    summary=f"Checked {unresolved['total_unresolved']} active incident(s)",
                    record_count=unresolved["total_unresolved"],
                )
            )

    # Deduplicate referenced_incidents by ticket_ref
    seen_refs = set()
    unique_refs = []
    for item in referenced_incidents:
        ref = item.get("ticket_ref")
        if ref and ref not in seen_refs:
            seen_refs.add(ref)
            unique_refs.append(item)

    # Synthesize response with configured LLM or deterministic grounded formatter
    redacted_tool_blob, _ = redact_sensitive_text(str(tool_outputs)[:6000])
    system_prompt = (
        "You are the NetOps Lite AI IT Operations Copilot. "
        "Answer the user's operational question using ONLY the authorized tool outputs inside <untrusted_data>. "
        "Be accurate, concise, and cite ticket references (INC-YYYY-XXXX) or KB document titles when present. "
        "Never fabricate metrics, tickets, or resolutions. Never claim to have modified records."
    )
    user_prompt = (
        f"User Role: {current_user['role']}\n"
        f"Question: {user_msg}\n\n"
        f"<untrusted_data>\n{redacted_tool_blob}\n</untrusted_data>"
    )

    provider = get_llm_provider()
    llm_res = await provider.generate(system_prompt=system_prompt, user_prompt=user_prompt)

    if not llm_res.is_fallback and llm_res.content.strip():
        answer = llm_res.content.strip()
        provider_used = llm_res.provider
        model_used = llm_res.model
    else:
        answer = _format_deterministic_copilot_reply(user_msg, tool_outputs)
        provider_used = "heuristic-copilot"
        model_used = "tool-grounded-v1"

    await write_audit_log(
        action="copilot.chat",
        resource_type="copilot",
        actor=current_user,
        details={"tools": [t.tool_name for t in tools_invoked], "provider": provider_used},
    )

    return CopilotChatResponse(
        answer=answer,
        tools_invoked=tools_invoked,
        referenced_incidents=unique_refs[:8],
        referenced_documents=referenced_documents[:5],
        provider_used=provider_used,
        model_used=model_used,
        timestamp=now,
    )


def _format_deterministic_copilot_reply(question: str, outputs: Dict[str, Any]) -> str:
    sections: List[str] = []

    if "incident_detail" in outputs:
        inc = outputs["incident_detail"]
        sections.append(
            f"**Incident {inc['ticket_ref']} — {inc['title']}**\n"
            f"- Status: `{inc['status']}` | Priority: `{inc['priority']}` ({inc['severity']}) | Category: `{inc['category']}`\n"
            f"- Assignee: {inc['assignee_name']} | SLA Breached: {'Yes' if inc['sla_breached'] else 'No'}\n"
            f"- Summary: {inc['description'][:300]}"
            + (f"\n- Error Payload: `{inc['error_message'][:220]}`" if inc.get("error_message") else "")
            + (f"\n- Recorded Resolution: {inc['resolution_summary']}" if inc.get("resolution_summary") else "")
        )

    if "monthly_common_incidents" in outputs:
        m = outputs["monthly_common_incidents"]
        if m["categories"]:
            cat_lines = "\n".join(
                f"- **{c['category']}**: {c['count']} incident(s)" for c in m["categories"][:6]
            )
            sections.append(
                f"**Most Common Incidents in {m['month']} ({m['total_this_month']} total):**\n{cat_lines}"
            )
        else:
            sections.append(f"No incidents have been recorded yet for {m['month']}.")

    if "sla_breached_incidents" in outputs:
        breached = outputs["sla_breached_incidents"]
        if breached:
            lines = "\n".join(
                f"- **{b['ticket_ref']}** ({b['priority']} / {b['status']}): {b['title']} — Assignee: {b['assignee_name']}"
                for b in breached[:8]
            )
            sections.append(f"**Incidents Exceeding SLA ({len(breached)}):**\n{lines}")
        else:
            sections.append("**SLA Status:** Zero authorized incidents are currently exceeding their SLA targets.")

    if "unresolved_summary" in outputs:
        u = outputs["unresolved_summary"]
        prio_str = ", ".join(f"{k}: {v}" for k, v in u["by_priority"].items()) or "None"
        status_str = ", ".join(f"{k}: {v}" for k, v in u["by_status"].items()) or "None"
        top_lines = "\n".join(
            f"- **{t['ticket_ref']}** [{t['priority']} | {t['status']}]: {t['title']}"
            + (" *(SLA Breached)*" if t["sla_breached"] else "")
            for t in u["top_unresolved"][:6]
        )
        sections.append(
            f"**Unresolved Incidents Summary ({u['total_unresolved']} active):**\n"
            f"- By Priority: {prio_str}\n"
            f"- By Status: {status_str}\n"
            + (f"\nRecent Unresolved Tickets:\n{top_lines}" if top_lines else "")
        )

    if "similar_resolved_tickets" in outputs:
        sims = outputs["similar_resolved_tickets"]
        if sims:
            lines = "\n".join(
                f"- **{s['ticket_ref']}** ({s['category']}): {s['title']} — *Resolution:* {s['resolution_summary']}"
                for s in sims[:5]
            )
            sections.append(f"**Similar Resolved Tickets:**\n{lines}")
        else:
            sections.append("No matching resolved tickets were found in authorized history.")

    if "knowledge_base_excerpts" in outputs:
        docs = outputs["knowledge_base_excerpts"]
        lines = "\n".join(
            f"- **{d['title']}** (Score {d['relevance_score']}): {d['excerpt'][:260]}"
            for d in docs[:3]
        )
        sections.append(f"**Relevant Troubleshooting Knowledge Base Passages:**\n{lines}")

    if not sections:
        return (
            f"I queried the authorized operational datasets for \"{question}\", but no directly "
            "matching incidents or knowledge base articles were found. Try referencing a specific "
            "ticket ID (e.g., `INC-2026-0001`), asking about SLA breaches, or uploading a troubleshooting guide."
        )

    return "\n\n".join(sections)
