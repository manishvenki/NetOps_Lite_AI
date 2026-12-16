from datetime import datetime, timezone
from math import ceil
from typing import Any, Dict, Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.audit import write_audit_log
from app.core.database import get_db
from app.core.security import (
    STAFF_ROLES,
    UserRole,
    hash_password,
    require_roles,
    sanitize_text,
    serialize_user_doc,
)
from app.models.auth import UserPublic
from app.models.common import MessageResponse, PaginatedResponse
from app.models.user import AdminCreateUserRequest, AdminUpdateUserRequest

router = APIRouter(prefix="/users", tags=["Users & RBAC"])


@router.get("", response_model=PaginatedResponse[UserPublic])
async def list_users(
    role: Optional[str] = None,
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: Dict[str, Any] = Depends(require_roles(STAFF_ROLES)),
):
    db = get_db()
    query: Dict[str, Any] = {}
    if role:
        query["role"] = role
    if is_active is not None:
        query["is_active"] = is_active
    if search:
        safe_q = sanitize_text(search, 100)
        query["$or"] = [
            {"full_name": {"$regex": safe_q, "$options": "i"}},
            {"email": {"$regex": safe_q, "$options": "i"}},
            {"department": {"$regex": safe_q, "$options": "i"}},
        ]

    total = await db.users.count_documents(query)
    skip = (page - 1) * page_size
    cursor = db.users.find(query).sort("created_at", -1).skip(skip).limit(page_size)
    docs = await cursor.to_list(length=page_size)

    return PaginatedResponse(
        items=[UserPublic(**serialize_user_doc(d)) for d in docs],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, ceil(total / page_size)) if total else 1,
    )


@router.get("/engineers", response_model=list[UserPublic])
async def list_support_engineers(
    current_user: Dict[str, Any] = Depends(require_roles(STAFF_ROLES)),
):
    db = get_db()
    cursor = db.users.find(
        {"role": {"$in": STAFF_ROLES}, "is_active": True}
    ).sort("full_name", 1)
    docs = await cursor.to_list(length=100)
    return [UserPublic(**serialize_user_doc(d)) for d in docs]


@router.post("", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: AdminCreateUserRequest,
    current_user: Dict[str, Any] = Depends(require_roles([UserRole.ADMIN])),
):
    db = get_db()
    email_norm = payload.email.strip().lower()
    if await db.users.find_one({"email": email_norm}):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email address is already registered",
        )

    now = datetime.now(timezone.utc)
    doc = {
        "full_name": sanitize_text(payload.full_name, 120),
        "email": email_norm,
        "password_hash": hash_password(payload.password),
        "role": payload.role.value,
        "department": sanitize_text(payload.department, 80) or "IT Operations",
        "is_active": True,
        "created_at": now,
        "updated_at": now,
    }
    res = await db.users.insert_one(doc)
    doc["_id"] = res.inserted_id
    user_dict = serialize_user_doc(doc)

    await write_audit_log(
        action="user.create",
        resource_type="user",
        resource_id=user_dict["id"],
        actor=current_user,
        details={"email": email_norm, "role": doc["role"]},
    )
    return UserPublic(**user_dict)


@router.patch("/{user_id}", response_model=UserPublic)
async def update_user(
    user_id: str,
    payload: AdminUpdateUserRequest,
    current_user: Dict[str, Any] = Depends(require_roles([UserRole.ADMIN])),
):
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid user ID")

    db = get_db()
    existing = await db.users.find_one({"_id": ObjectId(user_id)})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    if user_id == current_user["id"] and payload.is_active is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot deactivate their own account",
        )

    updates: Dict[str, Any] = {"updated_at": datetime.now(timezone.utc)}
    if payload.full_name is not None:
        updates["full_name"] = sanitize_text(payload.full_name, 120)
    if payload.role is not None:
        updates["role"] = payload.role.value
    if payload.department is not None:
        updates["department"] = sanitize_text(payload.department, 80)
    if payload.is_active is not None:
        updates["is_active"] = payload.is_active

    await db.users.update_one({"_id": ObjectId(user_id)}, {"$set": updates})
    updated = await db.users.find_one({"_id": ObjectId(user_id)})

    await write_audit_log(
        action="user.update",
        resource_type="user",
        resource_id=user_id,
        actor=current_user,
        details={k: v for k, v in updates.items() if k != "updated_at"},
    )
    return UserPublic(**serialize_user_doc(updated))


@router.delete("/{user_id}", response_model=MessageResponse)
async def deactivate_user(
    user_id: str,
    current_user: Dict[str, Any] = Depends(require_roles([UserRole.ADMIN])),
):
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid user ID")
    if user_id == current_user["id"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot deactivate your own account",
        )

    db = get_db()
    res = await db.users.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": {"is_active": False, "updated_at": datetime.now(timezone.utc)}},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    await write_audit_log(
        action="user.deactivate",
        resource_type="user",
        resource_id=user_id,
        actor=current_user,
    )
    return MessageResponse(message="User deactivated successfully")


@router.get("/audit-logs")
async def list_audit_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=30, ge=1, le=100),
    action: Optional[str] = None,
    current_user: Dict[str, Any] = Depends(require_roles([UserRole.ADMIN])),
):
    db = get_db()
    query: Dict[str, Any] = {}
    if action:
        query["action"] = {"$regex": sanitize_text(action, 80), "$options": "i"}
    total = await db.audit_logs.count_documents(query)
    skip = (page - 1) * page_size
    docs = (
        await db.audit_logs.find(query)
        .sort("created_at", -1)
        .skip(skip)
        .limit(page_size)
        .to_list(length=page_size)
    )
    items = []
    for d in docs:
        items.append(
            {
                "id": str(d["_id"]),
                "action": d["action"],
                "resource_type": d["resource_type"],
                "resource_id": d.get("resource_id"),
                "actor_id": d.get("actor_id"),
                "actor_email": d.get("actor_email"),
                "actor_role": d.get("actor_role"),
                "details": d.get("details", {}),
                "ip_address": d.get("ip_address"),
                "created_at": d["created_at"],
            }
        )
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, ceil(total / page_size)) if total else 1,
    }
