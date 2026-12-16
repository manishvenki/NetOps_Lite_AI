from datetime import datetime, timezone
from typing import Any, Dict, List

from app.core.database import get_db
from app.core.security import STAFF_ROLES
from app.models.analytics import (
    AnalyticsOverviewResponse,
    DistributionItem,
    EngineerWorkloadItem,
    MonthlyTrendItem,
    RecurringIssueItem,
)
from app.models.incident import IncidentPriority, IncidentStatus
from app.services.incident_service import compute_sla_breached


async def get_analytics_overview(current_user: Dict[str, Any]) -> AnalyticsOverviewResponse:
    db = get_db()
    is_staff = current_user["role"] in STAFF_ROLES
    base_match: Dict[str, Any] = {} if is_staff else {"reporter_id": current_user["id"]}

    # 1. Core counts & distributions via MongoDB aggregation pipelines
    total_incidents = await db.incidents.count_documents(base_match)
    resolved_statuses = [IncidentStatus.RESOLVED.value, IncidentStatus.CLOSED.value]
    resolved_incidents = await db.incidents.count_documents(
        {**base_match, "status": {"$in": resolved_statuses}}
    )
    open_incidents = total_incidents - resolved_incidents
    critical_incidents = await db.incidents.count_documents(
        {**base_match, "priority": IncidentPriority.CRITICAL.value}
    )

    cat_rows = await db.incidents.aggregate(
        [
            {"$match": base_match},
            {"$group": {"_id": "$category", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
        ]
    ).to_list(length=30)
    category_distribution = [
        DistributionItem(name=r["_id"] or "Uncategorized", count=r["count"]) for r in cat_rows
    ]

    prio_rows = await db.incidents.aggregate(
        [
            {"$match": base_match},
            {"$group": {"_id": "$priority", "count": {"$sum": 1}}},
        ]
    ).to_list(length=10)
    prio_order = ["Critical", "High", "Medium", "Low"]
    prio_map = {r["_id"]: r["count"] for r in prio_rows}
    priority_distribution = [
        DistributionItem(name=p, count=prio_map.get(p, 0)) for p in prio_order
    ]

    status_rows = await db.incidents.aggregate(
        [
            {"$match": base_match},
            {"$group": {"_id": "$status", "count": {"$sum": 1}}},
        ]
    ).to_list(length=10)
    status_order = ["Open", "Assigned", "In Progress", "Pending", "Resolved", "Closed"]
    status_map = {r["_id"]: r["count"] for r in status_rows}
    status_distribution = [
        DistributionItem(name=s, count=status_map.get(s, 0)) for s in status_order
    ]

    # 2. Resolution time, SLA compliance, and monthly trends from actual records
    all_inc_docs = await db.incidents.find(
        base_match,
        {
            "created_at": 1,
            "resolved_at": 1,
            "sla_due_at": 1,
            "status": 1,
            "priority": 1,
            "category": 1,
            "affected_system": 1,
            "ticket_ref": 1,
            "assignee_id": 1,
            "assignee_name": 1,
        },
    ).to_list(length=5000)

    resolution_hours_list: List[float] = []
    sla_breached_count = 0
    monthly_map: Dict[str, Dict[str, int]] = {}
    recurring_map: Dict[tuple[str, str], Dict[str, Any]] = {}
    workload_map: Dict[str, Dict[str, Any]] = {}

    for d in all_inc_docs:
        if compute_sla_breached(d):
            sla_breached_count += 1

        created = d.get("created_at")
        resolved = d.get("resolved_at")
        if created:
            if created.tzinfo is None:
                created = created.replace(tzinfo=timezone.utc)
            m_key = created.strftime("%Y-%m")
            bucket = monthly_map.setdefault(m_key, {"created": 0, "resolved": 0, "critical": 0})
            bucket["created"] += 1
            if d.get("priority") == IncidentPriority.CRITICAL.value:
                bucket["critical"] += 1

        if resolved and created:
            if resolved.tzinfo is None:
                resolved = resolved.replace(tzinfo=timezone.utc)
            delta_h = max(0.0, (resolved - created).total_seconds() / 3600.0)
            resolution_hours_list.append(delta_h)
            rm_key = resolved.strftime("%Y-%m")
            rb = monthly_map.setdefault(rm_key, {"created": 0, "resolved": 0, "critical": 0})
            rb["resolved"] += 1

        sys_name = d.get("affected_system") or "General Endpoint"
        rec_key = (d.get("category", "Other IT Support"), sys_name)
        rec_entry = recurring_map.setdefault(
            rec_key, {"count": 0, "latest_ticket_ref": d["ticket_ref"]}
        )
        rec_entry["count"] += 1
        rec_entry["latest_ticket_ref"] = d["ticket_ref"]

        if d.get("assignee_id"):
            aid = d["assignee_id"]
            w = workload_map.setdefault(
                aid,
                {
                    "engineer_id": aid,
                    "engineer_name": d.get("assignee_name") or "Engineer",
                    "open_count": 0,
                    "in_progress_count": 0,
                    "resolved_count": 0,
                    "total_assigned": 0,
                },
            )
            w["total_assigned"] += 1
            if d["status"] in resolved_statuses:
                w["resolved_count"] += 1
            elif d["status"] == IncidentStatus.IN_PROGRESS.value:
                w["in_progress_count"] += 1
            else:
                w["open_count"] += 1

    avg_res_hours = (
        round(sum(resolution_hours_list) / len(resolution_hours_list), 2)
        if resolution_hours_list
        else None
    )
    sla_compliance = (
        round(((total_incidents - sla_breached_count) / total_incidents) * 100.0, 1)
        if total_incidents > 0
        else 100.0
    )

    monthly_trends = [
        MonthlyTrendItem(
            month=m,
            created=vals["created"],
            resolved=vals["resolved"],
            critical=vals["critical"],
        )
        for m, vals in sorted(monthly_map.items())[-12:]
    ]

    recurring_sorted = sorted(
        recurring_map.items(), key=lambda item: item[1]["count"], reverse=True
    )[:8]
    recurring_incidents = [
        RecurringIssueItem(
            category=k[0],
            affected_system=k[1],
            count=v["count"],
            latest_ticket_ref=v["latest_ticket_ref"],
        )
        for k, v in recurring_sorted
    ]

    engineer_workload = sorted(
        [EngineerWorkloadItem(**w) for w in workload_map.values()],
        key=lambda x: x.total_assigned,
        reverse=True,
    )

    # 3. Log intelligence & Knowledge Base real counts
    log_match = {} if is_staff else {"uploaded_by": current_user["id"]}
    total_log_jobs = await db.log_analysis_jobs.count_documents(log_match)
    anom_agg = await db.log_analysis_jobs.aggregate(
        [
            {"$match": log_match},
            {"$group": {"_id": None, "total": {"$sum": "$anomaly_count"}}},
        ]
    ).to_list(length=1)
    total_anomalies = int(anom_agg[0]["total"]) if anom_agg else 0

    total_kb_docs = await db.knowledge_documents.count_documents(
        {"access_roles": current_user["role"]}
    )

    # 4. Recent activity feed
    act_query: Dict[str, Any] = {}
    if not is_staff:
        owned_ids = [str(d["_id"]) for d in all_inc_docs]
        act_query = {"incident_id": {"$in": owned_ids}}
    recent_act_docs = (
        await db.incident_activities.find(act_query)
        .sort("created_at", -1)
        .limit(12)
        .to_list(length=12)
    )
    recent_activities = [
        {
            "id": str(a["_id"]),
            "incident_id": a["incident_id"],
            "actor_name": a["actor_name"],
            "action": a["action"],
            "details": a.get("details", {}),
            "created_at": a["created_at"],
        }
        for a in recent_act_docs
    ]

    # 5. Evidence-backed AI operational insights (strictly computed from real DB numbers)
    ai_insights: List[Dict[str, Any]] = []
    if sla_breached_count > 0:
        ai_insights.append(
            {
                "severity": "critical",
                "title": f"{sla_breached_count} Incident(s) Exceeding SLA Target",
                "detail": f"Current SLA compliance is {sla_compliance}%. Prioritize overdue tickets in the incident queue.",
            }
        )
    if category_distribution:
        top_cat = category_distribution[0]
        ai_insights.append(
            {
                "severity": "info",
                "title": f"Top Incident Driver: {top_cat.name}",
                "detail": f"{top_cat.count} of {total_incidents} recorded incidents belong to '{top_cat.name}'.",
            }
        )
    if total_anomalies > 0:
        ai_insights.append(
            {
                "severity": "warning",
                "title": f"{total_anomalies} Statistical Log Anomaly Window(s) Flagged",
                "detail": f"Detected across {total_log_jobs} analyzed log file(s) using Isolation Forest.",
            }
        )
    if not ai_insights:
        ai_insights.append(
            {
                "severity": "success",
                "title": "Operational Baseline Healthy",
                "detail": "No SLA breaches or abnormal log spikes currently flagged.",
            }
        )

    return AnalyticsOverviewResponse(
        total_incidents=total_incidents,
        open_incidents=open_incidents,
        resolved_incidents=resolved_incidents,
        critical_incidents=critical_incidents,
        avg_resolution_hours=avg_res_hours,
        sla_compliance_rate=sla_compliance,
        sla_breached_count=sla_breached_count,
        total_log_jobs=total_log_jobs,
        total_anomalies_detected=total_anomalies,
        total_knowledge_docs=total_kb_docs,
        category_distribution=category_distribution,
        priority_distribution=priority_distribution,
        status_distribution=status_distribution,
        monthly_trends=monthly_trends,
        recurring_incidents=recurring_incidents,
        engineer_workload=engineer_workload,
        ai_insights=ai_insights,
        recent_activities=recent_activities,
        generated_at=datetime.now(timezone.utc),
    )
