import io
from datetime import datetime, timezone
from math import ceil
from typing import Any, Dict, List, Optional

from bson import ObjectId
from fastapi import HTTPException
from pymongo import ReturnDocument
from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.audit import write_audit_log
from app.core.database import get_db
from app.core.redaction import redact_sensitive_text
from app.core.security import STAFF_ROLES, sanitize_text
from app.models.incident import IncidentStatus
from app.models.report import ReportDetailResponse, ReportGenerateRequest, ReportSummary
from app.services.incident_service import compute_sla_breached
from app.services.llm_provider import extract_json_object, get_llm_provider


async def _next_report_ref() -> str:
    db = get_db()
    year = datetime.now(timezone.utc).year
    counter = await db.counters.find_one_and_update(
        {"_id": f"report_{year}"},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    seq = counter["seq"] if counter else 1
    return f"RPT-{year}-{seq:04d}"


async def generate_incident_report(
    payload: ReportGenerateRequest, current_user: Dict[str, Any]
) -> ReportDetailResponse:
    if not ObjectId.is_valid(payload.incident_id):
        raise HTTPException(status_code=400, detail="Invalid incident_id")

    db = get_db()
    incident = await db.incidents.find_one({"_id": ObjectId(payload.incident_id)})
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    if current_user["role"] not in STAFF_ROLES and incident["reporter_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied for this incident")

    activities = (
        await db.incident_activities.find({"incident_id": payload.incident_id})
        .sort("created_at", 1)
        .limit(100)
        .to_list(length=100)
    )
    timeline = [
        {
            "timestamp": a["created_at"].isoformat(),
            "actor": a["actor_name"],
            "action": a["action"],
            "details": a.get("details", {}),
        }
        for a in activities
    ]

    log_jobs: List[Dict[str, Any]] = []
    if payload.include_logs:
        log_jobs = (
            await db.log_analysis_jobs.find({"incident_id": payload.incident_id})
            .sort("created_at", -1)
            .limit(5)
            .to_list(length=5)
        )

    latest_rca = None
    if payload.include_rca:
        latest_rca = await db.ai_analysis_results.find_one(
            {"incident_id": payload.incident_id, "analysis_type": "root_cause_analysis"},
            sort=[("created_at", -1)],
        )

    supporting_evidence: List[str] = [
        f"Ticket {incident['ticket_ref']} reported by {incident['reporter_name']} on {incident['created_at'].isoformat()}."
    ]
    if incident.get("error_message"):
        supporting_evidence.append(f"Recorded error message: {incident['error_message'][:350]}")
    for lj in log_jobs:
        supporting_evidence.append(
            f"Log analysis '{lj['filename']}': {lj['parsed_events']} events, "
            f"{lj.get('severity_counts', {}).get('CRITICAL', 0)} CRITICAL, "
            f"{lj.get('severity_counts', {}).get('ERROR', 0)} ERROR, "
            f"{lj.get('anomaly_count', 0)} statistical anomaly window(s)."
        )

    if latest_rca and latest_rca.get("potential_root_causes"):
        top_causes = "; ".join(
            f"{c['hypothesis']} (Likelihood: {c['likelihood']})"
            for c in latest_rca["potential_root_causes"][:3]
        )
        potential_root_cause = (
            f"AI-inferred hypotheses (Confidence: {latest_rca['confidence_level']} — not yet confirmed unless verified): "
            f"{top_causes}"
        )
    else:
        potential_root_cause = (
            "No AI Root Cause Analysis has been executed for this incident yet. "
            "Root cause remains under investigation."
        )

    # Strictly ground resolution details — NEVER fabricate resolution info
    if incident["status"] in (IncidentStatus.RESOLVED.value, IncidentStatus.CLOSED.value):
        res_summary = incident.get("resolution_summary") or "Marked resolved without a detailed summary."
        res_steps = incident.get("resolution_steps")
        resolution_details = res_summary + (f"\nResolution Steps: {res_steps}" if res_steps else "")
    else:
        resolution_details = (
            f"Incident is currently in '{incident['status']}' status. "
            "No confirmed resolution has been recorded yet."
        )

    sla_breached = compute_sla_breached(incident)
    impact_assessment = (
        f"Priority: {incident['priority']} | Severity: {incident['severity']} | "
        f"Category: {incident['category']} | Affected System: {incident.get('affected_system') or 'Unspecified'} | "
        f"SLA Status: {'Breached' if sla_breached else 'Within SLA'} (Target: {incident['sla_due_at'].isoformat()})."
    )

    executive_summary = (
        f"Incident report for {incident['ticket_ref']} — '{incident['title']}'. "
        f"Current status is {incident['status']} with {incident['priority']} priority ({incident['severity']}). "
        f"Assigned to: {incident.get('assignee_name') or 'Unassigned'}. "
        f"{len(timeline)} activity event(s) and {len(log_jobs)} linked log analysis job(s) were reviewed."
    )
    preventive_recommendations = [
        "Document verified troubleshooting procedures into the NetOps Lite AI Knowledge Base upon ticket closure.",
        "Configure structured application log correlation so recurring error signatures surface early via Isolation Forest anomaly detection.",
        "Review SLA escalation paths if response or resolution targets were approached or exceeded.",
    ]

    # Optionally polish narrative with configured LLM strictly bounded to provided facts
    grounded_facts = (
        f"Ticket: {incident['ticket_ref']} | Title: {incident['title']}\n"
        f"Status: {incident['status']} | Priority: {incident['priority']} | Severity: {incident['severity']}\n"
        f"Impact: {impact_assessment}\n"
        f"Evidence: {supporting_evidence}\n"
        f"Potential Root Cause: {potential_root_cause}\n"
        f"Resolution: {resolution_details}\n"
    )
    redacted_facts, _ = redact_sensitive_text(grounded_facts)
    provider = get_llm_provider()
    llm_res = await provider.generate(
        system_prompt=(
            "You are an enterprise IT Operations Report Writer. Using ONLY the factual data inside "
            "<untrusted_data>, return strict JSON with keys: executive_summary (string) and "
            "preventive_recommendations (list of 3-5 strings). NEVER fabricate statistics, dates, or resolutions."
        ),
        user_prompt=f"<untrusted_data>\n{redacted_facts}\n</untrusted_data>",
        expect_json=True,
    )
    provider_used = "heuristic"
    if not llm_res.is_fallback and llm_res.content:
        data, err = extract_json_object(llm_res.content)
        if data and not err:
            if isinstance(data.get("executive_summary"), str) and data["executive_summary"].strip():
                executive_summary = sanitize_text(data["executive_summary"], 2000)
            if isinstance(data.get("preventive_recommendations"), list) and data["preventive_recommendations"]:
                preventive_recommendations = [
                    sanitize_text(str(r), 400) for r in data["preventive_recommendations"][:6]
                ]
            provider_used = llm_res.provider

    now = datetime.now(timezone.utc)
    report_ref = await _next_report_ref()
    title = sanitize_text(
        payload.title or f"Incident Intelligence Report — {incident['ticket_ref']}", 200
    )

    incident_details = {
        "ticket_ref": incident["ticket_ref"],
        "title": incident["title"],
        "description": incident["description"],
        "category": incident["category"],
        "subcategory": incident.get("subcategory", ""),
        "priority": incident["priority"],
        "severity": incident["severity"],
        "status": incident["status"],
        "affected_system": incident.get("affected_system", ""),
        "reporter": incident["reporter_name"],
        "assignee": incident.get("assignee_name") or "Unassigned",
        "created_at": incident["created_at"].isoformat(),
        "sla_due_at": incident["sla_due_at"].isoformat(),
        "sla_breached": sla_breached,
        "resolved_at": incident["resolved_at"].isoformat() if incident.get("resolved_at") else None,
    }

    doc = {
        "report_ref": report_ref,
        "incident_id": payload.incident_id,
        "ticket_ref": incident["ticket_ref"],
        "title": title,
        "incident_status": incident["status"],
        "priority": incident["priority"],
        "executive_summary": executive_summary,
        "incident_details": incident_details,
        "timeline": timeline,
        "impact_assessment": impact_assessment,
        "supporting_evidence": supporting_evidence,
        "potential_root_cause": potential_root_cause,
        "resolution_details": resolution_details,
        "preventive_recommendations": preventive_recommendations,
        "generated_by": current_user["id"],
        "generated_by_name": current_user["full_name"],
        "provider_used": provider_used,
        "created_at": now,
    }
    res = await db.reports.insert_one(doc)
    doc["id"] = str(res.inserted_id)

    await write_audit_log(
        action="report.generate",
        resource_type="report",
        resource_id=doc["id"],
        actor=current_user,
        details={"report_ref": report_ref, "ticket_ref": incident["ticket_ref"]},
    )

    return ReportDetailResponse(**doc)


async def list_reports(
    current_user: Dict[str, Any],
    incident_id: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
) -> Dict[str, Any]:
    db = get_db()
    query: Dict[str, Any] = {}
    if current_user["role"] not in STAFF_ROLES:
        query["generated_by"] = current_user["id"]
    if incident_id:
        query["incident_id"] = incident_id

    total = await db.reports.count_documents(query)
    skip = (page - 1) * page_size
    docs = (
        await db.reports.find(query)
        .sort("created_at", -1)
        .skip(skip)
        .limit(page_size)
        .to_list(length=page_size)
    )
    items = []
    for d in docs:
        items.append(
            ReportSummary(
                id=str(d["_id"]),
                report_ref=d["report_ref"],
                incident_id=d["incident_id"],
                ticket_ref=d["ticket_ref"],
                title=d["title"],
                incident_status=d["incident_status"],
                priority=d["priority"],
                generated_by=d["generated_by"],
                generated_by_name=d["generated_by_name"],
                provider_used=d.get("provider_used", "heuristic"),
                created_at=d["created_at"],
            )
        )
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, ceil(total / page_size)) if total else 1,
    }


async def get_report_detail(report_id: str, current_user: Dict[str, Any]) -> ReportDetailResponse:
    if not ObjectId.is_valid(report_id):
        raise HTTPException(status_code=400, detail="Invalid report ID")
    db = get_db()
    doc = await db.reports.find_one({"_id": ObjectId(report_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Report not found")
    if current_user["role"] not in STAFF_ROLES and doc["generated_by"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied for this report")
    doc["id"] = str(doc.pop("_id"))
    return ReportDetailResponse(**doc)


def render_report_pdf(report: ReportDetailResponse) -> bytes:
    """Render an enterprise-formatted PDF using ReportLab."""
    buffer = io.BytesIO()
    pdf = SimpleDocTemplate(
        buffer,
        pagesize=LETTER,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title=report.title,
    )
    styles = getSampleStyleSheet()
    crimson = colors.HexColor("#E11D48")
    dark_bg = colors.HexColor("#181818")
    slate = colors.HexColor("#334155")

    title_style = ParagraphStyle(
        "NetOpsTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=crimson,
        spaceAfter=6,
    )
    section_style = ParagraphStyle(
        "NetOpsSection",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=dark_bg,
        spaceBefore=12,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "NetOpsBody",
        parent=styles["BodyText"],
        fontSize=9.5,
        leading=14,
        textColor=slate,
    )

    def _safe(text: str) -> str:
        return (
            str(text or "")
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace("\n", "<br/>")
        )

    story: List[Any] = [
        Paragraph("NETOPS LITE AI — INCIDENT INTELLIGENCE REPORT", title_style),
        Paragraph(
            f"<b>{_safe(report.title)}</b><br/>"
            f"Report Ref: {_safe(report.report_ref)} | Ticket: {_safe(report.ticket_ref)} | "
            f"Generated By: {_safe(report.generated_by_name)} | Date: {report.created_at.strftime('%Y-%m-%d %H:%M UTC')}",
            body_style,
        ),
        Spacer(1, 10),
    ]

    det = report.incident_details
    meta_table = Table(
        [
            ["Ticket Ref", str(det.get("ticket_ref", "")), "Status", str(det.get("status", ""))],
            ["Priority", str(det.get("priority", "")), "Severity", str(det.get("severity", ""))],
            ["Category", str(det.get("category", "")), "Assignee", str(det.get("assignee", ""))],
            ["Affected System", str(det.get("affected_system") or "N/A"), "SLA Breached", "Yes" if det.get("sla_breached") else "No"],
        ],
        colWidths=[1.3 * inch, 2.2 * inch, 1.3 * inch, 2.2 * inch],
    )
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#F1F5F9")),
                ("TEXTCOLOR", (0, 0), (-1, -1), dark_bg),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 8))

    sections = [
        ("1. Executive Summary", report.executive_summary),
        ("2. Impact Assessment", report.impact_assessment),
        ("3. Potential Root Cause", report.potential_root_cause),
        ("4. Resolution Details", report.resolution_details),
    ]
    for heading, content in sections:
        story.append(Paragraph(heading, section_style))
        story.append(Paragraph(_safe(content), body_style))

    story.append(Paragraph("5. Supporting Evidence", section_style))
    for item in report.supporting_evidence:
        story.append(Paragraph(f"&bull; {_safe(item)}", body_style))

    story.append(Paragraph("6. Preventive Recommendations", section_style))
    for rec in report.preventive_recommendations:
        story.append(Paragraph(f"&bull; {_safe(rec)}", body_style))

    story.append(Paragraph("7. Incident Timeline", section_style))
    if report.timeline:
        tl_rows = [["Timestamp (UTC)", "Actor", "Event"]]
        for ev in report.timeline[:25]:
            tl_rows.append(
                [
                    str(ev.get("timestamp", ""))[:19],
                    str(ev.get("actor", "")),
                    str(ev.get("action", "")),
                ]
            )
        tl_table = Table(tl_rows, colWidths=[1.8 * inch, 1.8 * inch, 3.4 * inch])
        tl_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), dark_bg),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(tl_table)
    else:
        story.append(Paragraph("No timeline events recorded.", body_style))

    pdf.build(story)
    return buffer.getvalue()
