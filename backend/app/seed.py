"""
Idempotent database & RAG seed script for NetOps Lite AI.
Creates realistic enterprise IT Operations users, incidents, comments,
activities, sample log analysis jobs, and troubleshooting knowledge documents.
"""

import asyncio
import io
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import UploadFile

from app.core.database import db_manager, get_db
from app.core.security import ALL_ROLES, STAFF_ROLES, UserRole, hash_password, serialize_user_doc
from app.services import log_intelligence_service, rag_service

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_data"


async def seed_database() -> None:
    await db_manager.connect()
    db = get_db()
    now = datetime.now(timezone.utc)

    # 1. Seed Users (Admin, Support Engineers, Employee)
    seed_users = [
        {
            "full_name": "Elena Vance",
            "email": "admin@netopslite.ai",
            "password": "AdminPassword123!",
            "role": UserRole.ADMIN.value,
            "department": "IT Operations Leadership",
        },
        {
            "full_name": "Marcus Chen",
            "email": "marcus.support@netopslite.ai",
            "password": "SupportPassword123!",
            "role": UserRole.SUPPORT.value,
            "department": "Application Reliability",
        },
        {
            "full_name": "Priya Nair",
            "email": "priya.support@netopslite.ai",
            "password": "SupportPassword123!",
            "role": UserRole.SUPPORT.value,
            "department": "Endpoint & Identity Engineering",
        },
        {
            "full_name": "Jordan Rivera",
            "email": "employee@netopslite.ai",
            "password": "EmployeePassword123!",
            "role": UserRole.EMPLOYEE.value,
            "department": "Finance Operations",
        },
    ]

    user_map = {}
    for u in seed_users:
        existing = await db.users.find_one({"email": u["email"]})
        if not existing:
            doc = {
                "full_name": u["full_name"],
                "email": u["email"],
                "password_hash": hash_password(u["password"]),
                "role": u["role"],
                "department": u["department"],
                "is_active": True,
                "created_at": now - timedelta(days=45),
                "updated_at": now - timedelta(days=45),
            }
            res = await db.users.insert_one(doc)
            doc["_id"] = res.inserted_id
            user_map[u["email"]] = serialize_user_doc(doc)
        else:
            user_map[u["email"]] = serialize_user_doc(existing)

    admin = user_map["admin@netopslite.ai"]
    marcus = user_map["marcus.support@netopslite.ai"]
    priya = user_map["priya.support@netopslite.ai"]
    employee = user_map["employee@netopslite.ai"]

    # 2. Seed Incidents if collection is empty
    if await db.incidents.count_documents({}) == 0:
        seed_incidents = [
            {
                "ticket_ref": "INC-2026-0001",
                "title": "ERP Billing API returning HTTP 503 with connection pool exhaustion",
                "description": (
                    "Starting at 09:15 UTC, finance analysts report intermittent HTTP 503 errors "
                    "when generating monthly invoice batches in the ERP Billing Portal. "
                    "Retries trigger duplicate queue timeouts."
                ),
                "category": "Application Errors",
                "subcategory": "Database Connection Pool",
                "priority": "Critical",
                "severity": "Sev-1",
                "status": "In Progress",
                "affected_system": "ERP Billing API",
                "error_message": "TimeoutError: QueuePool limit of size 20 overflow 10 reached, connection timed out after 30.00s",
                "tags": ["erp", "pool-exhaustion", "http-503"],
                "reporter": employee,
                "assignee": marcus,
                "created_offset_hours": 6,  # Breaches 4h Critical SLA
                "resolved_offset_hours": None,
                "resolution_summary": None,
            },
            {
                "ticket_ref": "INC-2026-0002",
                "title": "SSO login loop affecting Okta OAuth callback for HR Portal",
                "description": (
                    "Multiple employees attempting to sign in to the HR Self-Service Portal are "
                    "redirected repeatedly back to the SSO prompt with an expired SAML/JWT assertion error."
                ),
                "category": "Account Access",
                "subcategory": "SSO / Identity Provider",
                "priority": "High",
                "severity": "Sev-2",
                "status": "Assigned",
                "affected_system": "Corporate SSO / HR Portal",
                "error_message": "AUTH_ERR_401: Invalid JWT audience or expired signing certificate thumbprint",
                "tags": ["sso", "oauth", "auth-401"],
                "reporter": employee,
                "assignee": priya,
                "created_offset_hours": 3,
                "resolved_offset_hours": None,
                "resolution_summary": None,
            },
            {
                "ticket_ref": "INC-2026-0003",
                "title": "Windows 11 workstation BSOD after cumulative graphics driver update",
                "description": (
                    "Engineering laptops running Build 24H2 encounter VIDEO_TDR_FAILURE blue screens "
                    "shortly after docking to dual 4K monitors following Tuesday's driver push."
                ),
                "category": "Operating System",
                "subcategory": "Driver Regression",
                "priority": "High",
                "severity": "Sev-2",
                "status": "Resolved",
                "affected_system": "Windows 11 Fleet",
                "error_message": "BugCheck 0x00000116 VIDEO_TDR_FAILURE igdkmd64.sys",
                "tags": ["windows-11", "bsod", "driver"],
                "reporter": admin,
                "assignee": priya,
                "created_offset_hours": 72,
                "resolved_offset_hours": 66,
                "resolution_summary": "Rolled back Intel graphics driver to verified v31.0.101.5333 via Intune policy and paused faulty update ring.",
                "resolution_steps": "1. Verified crash dump minidump via WinDbg. 2. Pushed rollback package. 3. Confirmed 0 crashes across 18 affected laptops.",
            },
            {
                "ticket_ref": "INC-2026-0004",
                "title": "Python analytics desktop package installer fails with exit code 1603",
                "description": (
                    "Automated MSI installer for internal DataPrep CLI fails halfway through deployment "
                    "with Windows Installer error 1603 due to locked VC++ runtime DLL."
                ),
                "category": "Installation Issues",
                "subcategory": "MSI Deployment",
                "priority": "Medium",
                "severity": "Sev-3",
                "status": "Open",
                "affected_system": "DataPrep CLI v4.2",
                "error_message": "MSI (s) Error 1603: Fatal error during installation. CustomAction RegisterRuntime returned 1603.",
                "tags": ["msi", "error-1603", "packaging"],
                "reporter": employee,
                "assignee": None,
                "created_offset_hours": 10,
                "resolved_offset_hours": None,
                "resolution_summary": None,
            },
            {
                "ticket_ref": "INC-2026-0005",
                "title": "Outlook desktop client freezes when opening encrypted PDF attachments",
                "description": (
                    "Users in Finance report Microsoft Outlook becoming unresponsive for 30-45 seconds "
                    "when previewing RMS-protected PDF documents."
                ),
                "category": "Software",
                "subcategory": "Email Client",
                "priority": "Medium",
                "severity": "Sev-3",
                "status": "Resolved",
                "affected_system": "Microsoft 365 Outlook",
                "error_message": "Application Hang EventID 1002 OUTLOOK.EXE pdfpreviewhandler.dll",
                "tags": ["outlook", "pdf", "office-365"],
                "reporter": employee,
                "assignee": priya,
                "created_offset_hours": 240,
                "resolved_offset_hours": 234,
                "resolution_summary": "Disabled legacy Adobe preview handler conflict and updated M365 channel to 2410.",
                "resolution_steps": "Applied registry fix for Preview Handlers and cleared local OST cache.",
            },
            {
                "ticket_ref": "INC-2026-0006",
                "title": "USB-C docking station intermittently disconnects external monitors and keyboard",
                "description": (
                    "Workstation dock drops USB peripherals every 20 minutes during video calls; "
                    "device manager logs USB xHCI controller reset events."
                ),
                "category": "Hardware",
                "subcategory": "Peripherals & Docks",
                "priority": "Low",
                "severity": "Sev-4",
                "status": "Pending",
                "affected_system": "Dell WD22TB4 Dock",
                "error_message": "Kernel-PnP Event 219: USB xHCI Compliant Host Controller reset",
                "tags": ["hardware", "dock", "usb-c"],
                "reporter": employee,
                "assignee": priya,
                "created_offset_hours": 30,
                "resolved_offset_hours": None,
                "resolution_summary": None,
            },
            {
                "ticket_ref": "INC-2026-0007",
                "title": "Order Processing Worker OutOfMemoryError during nightly batch reconciliation",
                "description": (
                    "Java batch reconciliation service crashed twice overnight with heap exhaustion "
                    "while processing Q4 ledger exports."
                ),
                "category": "Application Errors",
                "subcategory": "JVM Memory Exhaustion",
                "priority": "Critical",
                "severity": "Sev-1",
                "status": "Resolved",
                "affected_system": "Order Reconciliation Worker",
                "error_message": "java.lang.OutOfMemoryError: Java heap space at com.netops.reconcile.BatchLoader.loadAll(BatchLoader.java:142)",
                "tags": ["jvm", "oom", "batch-worker"],
                "reporter": admin,
                "assignee": marcus,
                "created_offset_hours": 420,
                "resolved_offset_hours": 417,
                "resolution_summary": "Switched BatchLoader from eager full-table fetch to streaming cursor (chunk size 500) and increased Xmx to 4G.",
                "resolution_steps": "Captured heap dump via jmap, identified unbounded ArrayList in BatchLoader.java:142, deployed streaming patch v2.14.1.",
            },
        ]

        sla_map = {"Critical": 4, "High": 8, "Medium": 24, "Low": 72}
        first_inc_id = None
        for idx, item in enumerate(seed_incidents, start=1):
            created_at = now - timedelta(hours=item["created_offset_hours"])
            resolved_at = (
                now - timedelta(hours=item["resolved_offset_hours"])
                if item.get("resolved_offset_hours") is not None
                else None
            )
            sla_due = created_at + timedelta(hours=sla_map[item["priority"]])
            doc = {
                "ticket_ref": item["ticket_ref"],
                "title": item["title"],
                "description": item["description"],
                "category": item["category"],
                "subcategory": item["subcategory"],
                "priority": item["priority"],
                "severity": item["severity"],
                "status": item["status"],
                "affected_system": item["affected_system"],
                "error_message": item["error_message"],
                "tags": item["tags"],
                "reporter_id": item["reporter"]["id"],
                "reporter_name": item["reporter"]["full_name"],
                "reporter_email": item["reporter"]["email"],
                "assignee_id": item["assignee"]["id"] if item["assignee"] else None,
                "assignee_name": item["assignee"]["full_name"] if item["assignee"] else None,
                "sla_due_at": sla_due,
                "resolution_summary": item.get("resolution_summary"),
                "resolution_steps": item.get("resolution_steps"),
                "resolved_at": resolved_at,
                "closed_at": None,
                "attachments": [],
                "comment_count": 1,
                "created_at": created_at,
                "updated_at": resolved_at or created_at,
            }
            res = await db.incidents.insert_one(doc)
            inc_id = str(res.inserted_id)
            if idx == 1:
                first_inc_id = inc_id

            await db.incident_activities.insert_one(
                {
                    "incident_id": inc_id,
                    "actor_id": item["reporter"]["id"],
                    "actor_name": item["reporter"]["full_name"],
                    "action": "incident.created",
                    "details": {"ticket_ref": item["ticket_ref"], "priority": item["priority"]},
                    "created_at": created_at,
                }
            )
            await db.incident_comments.insert_one(
                {
                    "incident_id": inc_id,
                    "author_id": marcus["id"],
                    "author_name": marcus["full_name"],
                    "author_role": marcus["role"],
                    "body": f"Initial triage started for {item['ticket_ref']}. Reviewing attached diagnostics and error signatures.",
                    "is_internal": False,
                    "created_at": created_at + timedelta(minutes=25),
                }
            )

        await db.counters.update_one(
            {"_id": f"incident_{now.year}"},
            {"$set": {"seq": len(seed_incidents)}},
            upsert=True,
        )

        # 3. Seed Sample Log Analysis Job linked to INC-2026-0001
        sample_log = SAMPLE_DIR / "erp_billing_outage.log"
        if sample_log.exists() and await db.log_analysis_jobs.count_documents({}) == 0:
            upload = UploadFile(
                filename=sample_log.name,
                file=io.BytesIO(sample_log.read_bytes()),
            )
            await log_intelligence_service.analyze_uploaded_log(
                file=upload, current_user=marcus, incident_id=first_inc_id
            )

    # 4. Seed Knowledge Base Guides into MongoDB + ChromaDB (self-healing if Chroma is empty)
    chroma_count = rag_service.vector_store.get_collection().count()
    if await db.knowledge_documents.count_documents({}) == 0 or chroma_count == 0:
        if chroma_count == 0:
            await db.knowledge_documents.delete_many({})
            await db.knowledge_chunks_metadata.delete_many({})
        kb_files = [
            (
                "kb_db_pool_troubleshooting.txt",
                "Database Connection Pool & HTTP 503 Troubleshooting Runbook",
                "Application Errors",
                "Standard diagnostic and mitigation guide for SQLAlchemy/HikariCP pool exhaustion and 503 timeouts.",
                ["database", "pool", "http-503", "erp"],
                ALL_ROLES,
            ),
            (
                "kb_sso_oauth_runbook.txt",
                "Corporate SSO & OAuth Token Expiration Remediation Guide",
                "Account Access",
                "Step-by-step identity provider certificate rotation, JWT clock skew, and login loop remediation.",
                ["sso", "oauth", "jwt", "auth"],
                ALL_ROLES,
            ),
            (
                "kb_internal_admin_incident_escalation.txt",
                "Internal IT Admin Escalation & Privileged Access Runbook",
                "Internal Operations",
                "Restricted runbook for IT Support Engineers and Administrators covering emergency break-glass escalation.",
                ["escalation", "internal", "admin"],
                STAFF_ROLES,
            ),
        ]
        for fname, title, cat, desc, tags, roles in kb_files:
            fpath = SAMPLE_DIR / fname
            if fpath.exists():
                upload = UploadFile(
                    filename=fname,
                    file=io.BytesIO(fpath.read_bytes()),
                )
                await rag_service.ingest_document(
                    file=upload,
                    title=title,
                    category=cat,
                    description=desc,
                    tags=tags,
                    access_roles=roles,
                    current_user=admin,
                )

    print("Seed completed successfully.")
    await db_manager.disconnect()


if __name__ == "__main__":
    asyncio.run(seed_database())
