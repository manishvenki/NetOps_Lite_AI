from datetime import datetime, timezone
from typing import Dict, Any

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.core.audit import write_audit_log
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import (
    UserRole,
    create_access_token,
    create_refresh_token,
    decode_token,
    get_current_user,
    hash_password,
    sanitize_text,
    serialize_user_doc,
    verify_password,
)
from app.models.auth import (
    AuthTokenResponse,
    ChangePasswordRequest,
    LoginRequest,
    ProfileUpdateRequest,
    RefreshTokenRequest,
    RegisterRequest,
    UserPublic,
)
from app.models.common import MessageResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _build_token_response(user_dict: Dict[str, Any]) -> AuthTokenResponse:
    settings = get_settings()
    access_token = create_access_token(
        user_id=user_dict["id"],
        email=user_dict["email"],
        role=user_dict["role"],
    )
    refresh_token = create_refresh_token(
        user_id=user_dict["id"],
        email=user_dict["email"],
        role=user_dict["role"],
    )
    return AuthTokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in_minutes=settings.access_token_expire_minutes,
        user=UserPublic(**user_dict),
    )


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, request: Request):
    db = get_db()
    email_norm = payload.email.strip().lower()
    existing = await db.users.find_one({"email": email_norm})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    now = datetime.now(timezone.utc)
    # First registered user in an empty workspace becomes Administrator; subsequent self-registrations are Employee
    user_count = await db.users.count_documents({})
    assigned_role = UserRole.ADMIN.value if user_count == 0 else UserRole.EMPLOYEE.value

    user_doc = {
        "full_name": sanitize_text(payload.full_name, 120),
        "email": email_norm,
        "password_hash": hash_password(payload.password),
        "role": assigned_role,
        "department": sanitize_text(payload.department, 80) or "Engineering",
        "is_active": True,
        "created_at": now,
        "updated_at": now,
    }
    res = await db.users.insert_one(user_doc)
    user_doc["_id"] = res.inserted_id
    user_dict = serialize_user_doc(user_doc)

    await write_audit_log(
        action="user.register",
        resource_type="user",
        resource_id=user_dict["id"],
        actor=user_dict,
        details={"role": assigned_role},
        ip_address=request.client.host if request.client else None,
    )
    return _build_token_response(user_dict)


@router.post("/login", response_model=AuthTokenResponse)
async def login(payload: LoginRequest, request: Request):
    db = get_db()
    email_norm = payload.email.strip().lower()
    user = await db.users.find_one({"email": email_norm})
    if not user or not verify_password(payload.password, user.get("password_hash", "")):
        await write_audit_log(
            action="auth.login_failed",
            resource_type="auth",
            details={"email": email_norm},
            ip_address=request.client.host if request.client else None,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated. Contact an administrator.",
        )

    user_dict = serialize_user_doc(user)
    await write_audit_log(
        action="auth.login",
        resource_type="auth",
        resource_id=user_dict["id"],
        actor=user_dict,
        ip_address=request.client.host if request.client else None,
    )
    return _build_token_response(user_dict)


@router.post("/refresh", response_model=AuthTokenResponse)
async def refresh_session(payload: RefreshTokenRequest):
    decoded = decode_token(payload.refresh_token, expected_type="refresh")
    user_id = decoded.get("sub")
    if not user_id or not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    db = get_db()
    revoked = await db.revoked_tokens.find_one({"jti": decoded.get("jti")})
    if revoked:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token has been revoked")

    user = await db.users.find_one({"_id": ObjectId(user_id)})
    if not user or not user.get("is_active", True):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User unavailable")

    user_dict = serialize_user_doc(user)
    return _build_token_response(user_dict)


@router.post("/logout", response_model=MessageResponse)
async def logout(
    request: Request,
    payload: RefreshTokenRequest | None = None,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    db = get_db()
    if payload and payload.refresh_token:
        try:
            decoded = decode_token(payload.refresh_token, expected_type="refresh")
            if decoded.get("jti"):
                await db.revoked_tokens.insert_one(
                    {
                        "jti": decoded["jti"],
                        "user_id": current_user["id"],
                        "revoked_at": datetime.now(timezone.utc),
                    }
                )
        except HTTPException:
            pass

    await write_audit_log(
        action="auth.logout",
        resource_type="auth",
        resource_id=current_user["id"],
        actor=current_user,
        ip_address=request.client.host if request.client else None,
    )
    return MessageResponse(message="Logged out successfully")


@router.get("/me", response_model=UserPublic)
async def get_me(current_user: Dict[str, Any] = Depends(get_current_user)):
    return UserPublic(**current_user)


@router.patch("/me", response_model=UserPublic)
async def update_profile(
    payload: ProfileUpdateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    db = get_db()
    updates: Dict[str, Any] = {"updated_at": datetime.now(timezone.utc)}
    if payload.full_name is not None:
        updates["full_name"] = sanitize_text(payload.full_name, 120)
    if payload.department is not None:
        updates["department"] = sanitize_text(payload.department, 80)

    await db.users.update_one({"_id": ObjectId(current_user["id"])}, {"$set": updates})
    updated = await db.users.find_one({"_id": ObjectId(current_user["id"])})
    return UserPublic(**serialize_user_doc(updated))


@router.post("/change-password", response_model=MessageResponse)
async def change_password(
    payload: ChangePasswordRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    db = get_db()
    user = await db.users.find_one({"_id": ObjectId(current_user["id"])})
    if not user or not verify_password(payload.current_password, user.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    await db.users.update_one(
        {"_id": ObjectId(current_user["id"])},
        {
            "$set": {
                "password_hash": hash_password(payload.new_password),
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )
    await write_audit_log(
        action="auth.password_changed",
        resource_type="user",
        resource_id=current_user["id"],
        actor=current_user,
    )
    return MessageResponse(message="Password updated successfully")
