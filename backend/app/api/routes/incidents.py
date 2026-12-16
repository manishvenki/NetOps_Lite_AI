from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from fastapi.responses import FileResponse

from app.core.security import UserRole, get_current_user, require_roles
from app.models.common import MessageResponse, PaginatedResponse
from app.models.incident import (
    AttachmentMeta,
    CommentCreateRequest,
    CommentResponse,
    IncidentCreateRequest,
    IncidentDetailResponse,
    IncidentSummary,
    IncidentUpdateRequest,
)
from app.services import incident_service

router = APIRouter(prefix="/incidents", tags=["Incidents"])


@router.get("", response_model=PaginatedResponse[IncidentSummary])
async def list_incidents(
    search: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    priority: Optional[str] = None,
    category: Optional[str] = None,
    assignee_id: Optional[str] = None,
    sla_breached: Optional[bool] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    data = await incident_service.list_incidents(
        current_user=current_user,
        search=search,
        status_filter=status_filter,
        priority=priority,
        category=category,
        assignee_id=assignee_id,
        sla_breached=sla_breached,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(**data)


@router.post("", response_model=IncidentSummary, status_code=status.HTTP_201_CREATED)
async def create_incident(
    payload: IncidentCreateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    return await incident_service.create_incident(payload, current_user)


@router.get("/{incident_id}", response_model=IncidentDetailResponse)
async def get_incident(
    incident_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    return await incident_service.get_incident_detail(incident_id, current_user)


@router.patch("/{incident_id}", response_model=IncidentSummary)
async def update_incident(
    incident_id: str,
    payload: IncidentUpdateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    return await incident_service.update_incident(incident_id, payload, current_user)


@router.delete("/{incident_id}", response_model=MessageResponse)
async def delete_incident(
    incident_id: str,
    current_user: Dict[str, Any] = Depends(require_roles([UserRole.ADMIN])),
):
    await incident_service.delete_incident(incident_id, current_user)
    return MessageResponse(message="Incident deleted successfully")


@router.post(
    "/{incident_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_comment(
    incident_id: str,
    payload: CommentCreateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    return await incident_service.add_comment(incident_id, payload, current_user)


@router.post(
    "/{incident_id}/attachments",
    response_model=AttachmentMeta,
    status_code=status.HTTP_201_CREATED,
)
async def upload_attachment(
    incident_id: str,
    file: UploadFile = File(...),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    return await incident_service.upload_attachment(incident_id, file, current_user)


@router.get("/{incident_id}/attachments/{attachment_id}")
async def download_attachment(
    incident_id: str,
    attachment_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    path, filename, content_type = await incident_service.get_attachment_path(
        incident_id, attachment_id, current_user
    )
    return FileResponse(path=path, filename=filename, media_type=content_type)
