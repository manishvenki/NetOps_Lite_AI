import os
import re
import uuid
from datetime import datetime, timedelta, timezone
from math import ceil
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from bson import ObjectId
from fastapi import HTTPException, UploadFile, status
from pymongo import ReturnDocument

from app.core.audit import write_audit_log
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import STAFF_ROLES, UserRole, sanitize_text
from app.models.incident import (
    ActivityResponse,
    AttachmentMeta,
    CommentCreateRequest,
    CommentResponse,
    IncidentCreateRequest,
    IncidentDetailResponse,
    IncidentStatus,
    IncidentSummary,
    IncidentUpdateRequest,
    SLA_HOURS_BY_PRIORITY,
)

ALLOWED_ATTACHMENT_EXTS = {".log", ".txt", ".csv", ".pdf", ".png", ".jpg", ".jpeg", ".json"}


def _ensure_aware(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def compute_sla_breached(doc: Dict[str, Any]) -> bool:
    sla_due = _ensure_aware(doc.get("sla_due_at"))
    if not sla_due:
        return False
    status_val = doc.get("status")
    resolved_at = _ensure_aware(doc.get("resolved_at"))
    if status_val in (IncidentStatus.RESOLVED.value, IncidentStatus.CLOSED.value):
        if resolved_at:
            return resolved_at > sla_due
        return False
    return datetime.now(timezone.utc) > sla_due


async def _next_ticket_ref() -> str:
    db = get_db()
    year = datetime.now(timezone.utc).year
    counter = await db.counters.find_one_and_update(
        {"_id": f"incident_{year}"},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    seq = counter["seq"] if counter else 1
    return f"INC-{year}-{seq:04d}"


async def log_incident_activity(
    incident_id: str,
    action: str,
    actor: Optional[Dict[str, Any]],
    details: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    db = get_db()
    entry = {
        "incident_id": incident_id,
        "actor_id": actor["id"] if actor else None,
        "actor_name": actor["full_name"] if actor else "System",
        "action": action,
        "details": details or {},
        "created_at": datetime.now(timezone.utc),
    }
    res = await db.incident_activities.insert_one(entry)
    entry["_id"] = res.inserted_id
    return entry


def _serialize_summary(doc: Dict[str, Any], comment_count: int = 0) -> IncidentSummary:
    return IncidentSummary(
        id=str(doc["_id"]),
        ticket_ref=doc["ticket_ref"],
        title=doc["title"],
        description=doc["description"],
        category=doc["category"],
        subcategory=doc.get("subcategory", ""),
        priority=doc["priority"],
        severity=doc["severity"],
        status=doc["status"],
        affected_system=doc.get("affected_system", ""),
        error_message=doc.get("error_message", ""),
        tags=doc.get("tags", []),
        reporter_id=doc["reporter_id"],
        reporter_name=doc["reporter_name"],
        reporter_email=doc["reporter_email"],
        assignee_id=doc.get("assignee_id"),
        assignee_name=doc.get("assignee_name"),
        sla_due_at=_ensure_aware(doc["sla_due_at"]) or datetime.now(timezone.utc),
        sla_breached=compute_sla_breached(doc),
        resolution_summary=doc.get("resolution_summary"),
        resolution_steps=doc.get("resolution_steps"),
        resolved_at=_ensure_aware(doc.get("resolved_at")),
        closed_at=_ensure_aware(doc.get("closed_at")),
        attachment_count=len(doc.get("attachments", [])),
        comment_count=comment_count or doc.get("comment_count", 0),
        created_at=_ensure_aware(doc["created_at"]) or datetime.now(timezone.utc),
        updated_at=_ensure_aware(doc["updated_at"]) or datetime.now(timezone.utc),
    )


def _check_incident_access(doc: Dict[str, Any], user: Dict[str, Any]) -> None:
    if user["role"] in STAFF_ROLES:
        return
    if doc.get("reporter_id") != user["id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this incident",
        )


async def create_incident(
    payload: IncidentCreateRequest, current_user: Dict[str, Any]
) -> IncidentSummary:
    db = get_db()
    now = datetime.now(timezone.utc)
    ticket_ref = await _next_ticket_ref()
    sla_hours = SLA_HOURS_BY_PRIORITY.get(payload.priority.value, 24)
    clean_tags = [sanitize_text(t, 40) for t in payload.tags if t.strip()][:10]

    doc = {
        "ticket_ref": ticket_ref,
        "title": sanitize_text(payload.title, 200),
        "description": sanitize_text(payload.description, 8000),
        "category": payload.category.value,
        "subcategory": sanitize_text(payload.subcategory, 100),
        "priority": payload.priority.value,
        "severity": payload.severity.value,
        "status": IncidentStatus.OPEN.value,
        "affected_system": sanitize_text(payload.affected_system, 120),
        "error_message": sanitize_text(payload.error_message, 4000),
        "tags": clean_tags,
        "reporter_id": current_user["id"],
        "reporter_name": current_user["full_name"],
        "reporter_email": current_user["email"],
        "assignee_id": None,
        "assignee_name": None,
        "sla_due_at": now + timedelta(hours=sla_hours),
        "resolution_summary": None,
        "resolution_steps": None,
        "resolved_at": None,
        "closed_at": None,
        "attachments": [],
        "comment_count": 0,
        "created_at": now,
        "updated_at": now,
    }
    res = await db.incidents.insert_one(doc)
    doc["_id"] = res.inserted_id
    incident_id = str(res.inserted_id)

    await log_incident_activity(
        incident_id=incident_id,
        action="incident.created",
        actor=current_user,
        details={
            "ticket_ref": ticket_ref,
            "priority": doc["priority"],
            "category": doc["category"],
        },
    )
    await write_audit_log(
        action="incident.create",
        resource_type="incident",
        resource_id=incident_id,
        actor=current_user,
        details={"ticket_ref": ticket_ref},
    )
    return _serialize_summary(doc)


async def list_incidents(
    current_user: Dict[str, Any],
    search: Optional[str] = None,
    status_filter: Optional[str] = None,
    priority: Optional[str] = None,
    category: Optional[str] = None,
    assignee_id: Optional[str] = None,
    sla_breached: Optional[bool] = None,
    page: int = 1,
    page_size: int = 20,
) -> Dict[str, Any]:
    db = get_db()
    query: Dict[str, Any] = {}

    if current_user["role"] not in STAFF_ROLES:
        query["reporter_id"] = current_user["id"]

    if status_filter:
        query["status"] = status_filter
    if priority:
        query["priority"] = priority
    if category:
        query["category"] = category
    if assignee_id:
        if assignee_id == "unassigned":
            query["assignee_id"] = None
        else:
            query["assignee_id"] = assignee_id

    if search:
        safe_q = re.escape(sanitize_text(search, 120))
        query["$or"] = [
            {"ticket_ref": {"$regex": safe_q, "$options": "i"}},
            {"title": {"$regex": safe_q, "$options": "i"}},
            {"description": {"$regex": safe_q, "$options": "i"}},
            {"affected_system": {"$regex": safe_q, "$options": "i"}},
            {"error_message": {"$regex": safe_q, "$options": "i"}},
        ]

    if sla_breached is True:
        now = datetime.now(timezone.utc)
        query["$and"] = query.get("$and", []) + [
            {
                "$or": [
                    {
                        "status": {"$nin": [IncidentStatus.RESOLVED.value, IncidentStatus.CLOSED.value]},
                        "sla_due_at": {"$lt": now},
                    },
                    {
                        "status": {"$in": [IncidentStatus.RESOLVED.value, IncidentStatus.CLOSED.value]},
                        "$expr": {"$gt": ["$resolved_at", "$sla_due_at"]},
                    },
                ]
            }
        ]

    total = await db.incidents.count_documents(query)
    skip = (page - 1) * page_size
    docs = (
        await db.incidents.find(query)
        .sort("created_at", -1)
        .skip(skip)
        .limit(page_size)
        .to_list(length=page_size)
    )

    items = [_serialize_summary(d) for d in docs]
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, ceil(total / page_size)) if total else 1,
    }


async def get_incident_detail(
    incident_id: str, current_user: Dict[str, Any]
) -> IncidentDetailResponse:
    if not ObjectId.is_valid(incident_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid incident ID")

    db = get_db()
    doc = await db.incidents.find_one({"_id": ObjectId(incident_id)})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found")

    _check_incident_access(doc, current_user)

    comment_query: Dict[str, Any] = {"incident_id": incident_id}
    if current_user["role"] not in STAFF_ROLES:
        comment_query["is_internal"] = False

    comment_docs = (
        await db.incident_comments.find(comment_query)
        .sort("created_at", 1)
        .to_list(length=500)
    )
    activity_docs = (
        await db.incident_activities.find({"incident_id": incident_id})
        .sort("created_at", -1)
        .to_list(length=200)
    )

    summary = _serialize_summary(doc, comment_count=len(comment_docs))
    attachments = [
        AttachmentMeta(
            id=a["id"],
            filename=a["filename"],
            content_type=a["content_type"],
            size_bytes=a["size_bytes"],
            uploaded_by=a["uploaded_by"],
            uploaded_by_name=a["uploaded_by_name"],
            uploaded_at=_ensure_aware(a["uploaded_at"]) or datetime.now(timezone.utc),
        )
        for a in doc.get("attachments", [])
    ]
    comments = [
        CommentResponse(
            id=str(c["_id"]),
            incident_id=c["incident_id"],
            author_id=c["author_id"],
            author_name=c["author_name"],
            author_role=c["author_role"],
            body=c["body"],
            is_internal=c.get("is_internal", False),
            created_at=_ensure_aware(c["created_at"]) or datetime.now(timezone.utc),
        )
        for c in comment_docs
    ]
    activities = [
        ActivityResponse(
            id=str(a["_id"]),
            incident_id=a["incident_id"],
            actor_id=a.get("actor_id"),
            actor_name=a["actor_name"],
            action=a["action"],
            details=a.get("details", {}),
            created_at=_ensure_aware(a["created_at"]) or datetime.now(timezone.utc),
        )
        for a in activity_docs
    ]

    return IncidentDetailResponse(
        **summary.model_dump(),
        attachments=attachments,
        comments=comments,
        activities=activities,
    )


async def update_incident(
    incident_id: str, payload: IncidentUpdateRequest, current_user: Dict[str, Any]
) -> IncidentSummary:
    if not ObjectId.is_valid(incident_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid incident ID")

    db = get_db()
    doc = await db.incidents.find_one({"_id": ObjectId(incident_id)})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found")

    _check_incident_access(doc, current_user)
    is_staff = current_user["role"] in STAFF_ROLES

    if not is_staff:
        restricted_fields = [
            payload.status,
            payload.assignee_id,
            payload.priority,
            payload.severity,
            payload.resolution_summary,
            payload.resolution_steps,
        ]
        if any(f is not None for f in restricted_fields):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only IT Support Engineers or Administrators can modify ticket triage, assignment, status, or resolution",
            )

    now = datetime.now(timezone.utc)
    updates: Dict[str, Any] = {"updated_at": now}
    changes: Dict[str, Any] = {}

    if payload.title is not None:
        val = sanitize_text(payload.title, 200)
        if val != doc["title"]:
            updates["title"] = val
            changes["title"] = {"from": doc["title"], "to": val}
    if payload.description is not None:
        val = sanitize_text(payload.description, 8000)
        if val != doc["description"]:
            updates["description"] = val
            changes["description"] = "updated"
    if payload.category is not None and payload.category.value != doc["category"]:
        updates["category"] = payload.category.value
        changes["category"] = {"from": doc["category"], "to": payload.category.value}
    if payload.subcategory is not None:
        updates["subcategory"] = sanitize_text(payload.subcategory, 100)
    if payload.affected_system is not None:
        updates["affected_system"] = sanitize_text(payload.affected_system, 120)
    if payload.error_message is not None:
        updates["error_message"] = sanitize_text(payload.error_message, 4000)
    if payload.tags is not None:
        updates["tags"] = [sanitize_text(t, 40) for t in payload.tags if t.strip()][:10]

    if payload.priority is not None and payload.priority.value != doc["priority"]:
        updates["priority"] = payload.priority.value
        sla_hours = SLA_HOURS_BY_PRIORITY.get(payload.priority.value, 24)
        created = _ensure_aware(doc["created_at"]) or now
        updates["sla_due_at"] = created + timedelta(hours=sla_hours)
        changes["priority"] = {"from": doc["priority"], "to": payload.priority.value}

    if payload.severity is not None and payload.severity.value != doc["severity"]:
        updates["severity"] = payload.severity.value
        changes["severity"] = {"from": doc["severity"], "to": payload.severity.value}

    if payload.assignee_id is not None:
        if payload.assignee_id == "":
            updates["assignee_id"] = None
            updates["assignee_name"] = None
            changes["assignee"] = {"from": doc.get("assignee_name"), "to": None}
        else:
            if not ObjectId.is_valid(payload.assignee_id):
                raise HTTPException(status_code=400, detail="Invalid assignee_id")
            assignee = await db.users.find_one({"_id": ObjectId(payload.assignee_id)})
            if not assignee or assignee.get("role") not in STAFF_ROLES:
                raise HTTPException(
                    status_code=400, detail="Assignee must be an active IT Support Engineer or Administrator"
                )
            updates["assignee_id"] = str(assignee["_id"])
            updates["assignee_name"] = assignee["full_name"]
            changes["assignee"] = {"from": doc.get("assignee_name"), "to": assignee["full_name"]}
            if doc["status"] == IncidentStatus.OPEN.value and payload.status is None:
                updates["status"] = IncidentStatus.ASSIGNED.value
                changes["status"] = {"from": doc["status"], "to": IncidentStatus.ASSIGNED.value}

    if payload.status is not None and payload.status.value != doc["status"]:
        updates["status"] = payload.status.value
        changes["status"] = {"from": doc["status"], "to": payload.status.value}
        if payload.status == IncidentStatus.RESOLVED and not doc.get("resolved_at"):
            updates["resolved_at"] = now
        elif payload.status == IncidentStatus.CLOSED:
            if not doc.get("resolved_at"):
                updates["resolved_at"] = now
            updates["closed_at"] = now

    if payload.resolution_summary is not None:
        updates["resolution_summary"] = sanitize_text(payload.resolution_summary, 4000)
        changes["resolution_summary"] = "updated"
    if payload.resolution_steps is not None:
        updates["resolution_steps"] = sanitize_text(payload.resolution_steps, 4000)
        changes["resolution_steps"] = "updated"

    await db.incidents.update_one({"_id": ObjectId(incident_id)}, {"$set": updates})
    updated = await db.incidents.find_one({"_id": ObjectId(incident_id)})

    if changes:
        await log_incident_activity(
            incident_id=incident_id,
            action="incident.updated",
            actor=current_user,
            details={"changes": changes},
        )
        await write_audit_log(
            action="incident.update",
            resource_type="incident",
            resource_id=incident_id,
            actor=current_user,
            details={"ticket_ref": doc["ticket_ref"], "changes": changes},
        )
    return _serialize_summary(updated)


async def add_comment(
    incident_id: str, payload: CommentCreateRequest, current_user: Dict[str, Any]
) -> CommentResponse:
    if not ObjectId.is_valid(incident_id):
        raise HTTPException(status_code=400, detail="Invalid incident ID")

    db = get_db()
    doc = await db.incidents.find_one({"_id": ObjectId(incident_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Incident not found")

    _check_incident_access(doc, current_user)

    if payload.is_internal and current_user["role"] not in STAFF_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only IT Support Engineers and Administrators can create internal notes",
        )

    now = datetime.now(timezone.utc)
    comment_doc = {
        "incident_id": incident_id,
        "author_id": current_user["id"],
        "author_name": current_user["full_name"],
        "author_role": current_user["role"],
        "body": sanitize_text(payload.body, 4000),
        "is_internal": payload.is_internal,
        "created_at": now,
    }
    res = await db.incident_comments.insert_one(comment_doc)
    await db.incidents.update_one(
        {"_id": ObjectId(incident_id)},
        {"$inc": {"comment_count": 1}, "$set": {"updated_at": now}},
    )
    await log_incident_activity(
        incident_id=incident_id,
        action="incident.internal_note_added" if payload.is_internal else "incident.comment_added",
        actor=current_user,
        details={"is_internal": payload.is_internal},
    )

    return CommentResponse(
        id=str(res.inserted_id),
        incident_id=incident_id,
        author_id=comment_doc["author_id"],
        author_name=comment_doc["author_name"],
        author_role=comment_doc["author_role"],
        body=comment_doc["body"],
        is_internal=comment_doc["is_internal"],
        created_at=now,
    )


async def upload_attachment(
    incident_id: str, file: UploadFile, current_user: Dict[str, Any]
) -> AttachmentMeta:
    if not ObjectId.is_valid(incident_id):
        raise HTTPException(status_code=400, detail="Invalid incident ID")

    db = get_db()
    doc = await db.incidents.find_one({"_id": ObjectId(incident_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Incident not found")

    _check_incident_access(doc, current_user)

    original_name = os.path.basename(file.filename or "attachment.txt")
    ext = Path(original_name).suffix.lower()
    if ext not in ALLOWED_ATTACHMENT_EXTS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension '{ext}'. Allowed: {', '.join(sorted(ALLOWED_ATTACHMENT_EXTS))}",
        )

    settings = get_settings()
    max_bytes = settings.max_attachment_upload_mb * 1024 * 1024
    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Attachment exceeds maximum allowed size of {settings.max_attachment_upload_mb} MB",
        )

    attachment_id = str(uuid.uuid4())
    storage_dir = Path(settings.upload_dir) / "incidents" / incident_id
    storage_dir.mkdir(parents=True, exist_ok=True)
    stored_path = storage_dir / f"{attachment_id}{ext}"
    stored_path.write_bytes(content)

    now = datetime.now(timezone.utc)
    meta = {
        "id": attachment_id,
        "filename": sanitize_text(original_name, 180),
        "stored_path": str(stored_path),
        "content_type": file.content_type or "application/octet-stream",
        "size_bytes": len(content),
        "uploaded_by": current_user["id"],
        "uploaded_by_name": current_user["full_name"],
        "uploaded_at": now,
    }
    await db.incidents.update_one(
        {"_id": ObjectId(incident_id)},
        {"$push": {"attachments": meta}, "$set": {"updated_at": now}},
    )
    await log_incident_activity(
        incident_id=incident_id,
        action="incident.attachment_uploaded",
        actor=current_user,
        details={"filename": meta["filename"], "size_bytes": meta["size_bytes"]},
    )
    return AttachmentMeta(
        id=meta["id"],
        filename=meta["filename"],
        content_type=meta["content_type"],
        size_bytes=meta["size_bytes"],
        uploaded_by=meta["uploaded_by"],
        uploaded_by_name=meta["uploaded_by_name"],
        uploaded_at=now,
    )


async def get_attachment_path(
    incident_id: str, attachment_id: str, current_user: Dict[str, Any]
) -> Tuple[Path, str, str]:
    if not ObjectId.is_valid(incident_id):
        raise HTTPException(status_code=400, detail="Invalid incident ID")

    db = get_db()
    doc = await db.incidents.find_one({"_id": ObjectId(incident_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Incident not found")
    _check_incident_access(doc, current_user)

    for att in doc.get("attachments", []):
        if att["id"] == attachment_id:
            path = Path(att["stored_path"])
            if not path.exists():
                raise HTTPException(status_code=404, detail="Attachment file missing on disk")
            return path, att["filename"], att.get("content_type", "application/octet-stream")

    raise HTTPException(status_code=404, detail="Attachment not found")


async def delete_incident(incident_id: str, current_user: Dict[str, Any]) -> None:
    if current_user["role"] != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Administrator role required")
    if not ObjectId.is_valid(incident_id):
        raise HTTPException(status_code=400, detail="Invalid incident ID")

    db = get_db()
    doc = await db.incidents.find_one({"_id": ObjectId(incident_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Incident not found")

    await db.incidents.delete_one({"_id": ObjectId(incident_id)})
    await db.incident_comments.delete_many({"incident_id": incident_id})
    await db.incident_activities.delete_many({"incident_id": incident_id})
    await write_audit_log(
        action="incident.delete",
        resource_type="incident",
        resource_id=incident_id,
        actor=current_user,
        details={"ticket_ref": doc["ticket_ref"]},
    )
