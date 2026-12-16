from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class IncidentCategory(str, Enum):
    SOFTWARE = "Software"
    HARDWARE = "Hardware"
    APPLICATION_ERRORS = "Application Errors"
    OPERATING_SYSTEM = "Operating System"
    ACCOUNT_ACCESS = "Account Access"
    INSTALLATION_ISSUES = "Installation Issues"
    OTHER = "Other IT Support"


class IncidentPriority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class IncidentSeverity(str, Enum):
    SEV4 = "Sev-4"
    SEV3 = "Sev-3"
    SEV2 = "Sev-2"
    SEV1 = "Sev-1"


class IncidentStatus(str, Enum):
    OPEN = "Open"
    ASSIGNED = "Assigned"
    IN_PROGRESS = "In Progress"
    PENDING = "Pending"
    RESOLVED = "Resolved"
    CLOSED = "Closed"


SLA_HOURS_BY_PRIORITY = {
    IncidentPriority.CRITICAL.value: 4,
    IncidentPriority.HIGH.value: 8,
    IncidentPriority.MEDIUM.value: 24,
    IncidentPriority.LOW.value: 72,
}


class IncidentCreateRequest(BaseModel):
    title: str = Field(..., min_length=4, max_length=200)
    description: str = Field(..., min_length=10, max_length=8000)
    category: IncidentCategory = IncidentCategory.OTHER
    subcategory: str = Field(default="", max_length=100)
    priority: IncidentPriority = IncidentPriority.MEDIUM
    severity: IncidentSeverity = IncidentSeverity.SEV3
    affected_system: str = Field(default="", max_length=120)
    error_message: str = Field(default="", max_length=4000)
    tags: List[str] = Field(default_factory=list, max_length=10)


class IncidentUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=4, max_length=200)
    description: Optional[str] = Field(default=None, min_length=10, max_length=8000)
    category: Optional[IncidentCategory] = None
    subcategory: Optional[str] = Field(default=None, max_length=100)
    priority: Optional[IncidentPriority] = None
    severity: Optional[IncidentSeverity] = None
    status: Optional[IncidentStatus] = None
    assignee_id: Optional[str] = None
    affected_system: Optional[str] = Field(default=None, max_length=120)
    error_message: Optional[str] = Field(default=None, max_length=4000)
    resolution_summary: Optional[str] = Field(default=None, max_length=4000)
    resolution_steps: Optional[str] = Field(default=None, max_length=4000)
    tags: Optional[List[str]] = None


class CommentCreateRequest(BaseModel):
    body: str = Field(..., min_length=1, max_length=4000)
    is_internal: bool = False


class AttachmentMeta(BaseModel):
    id: str
    filename: str
    content_type: str
    size_bytes: int
    uploaded_by: str
    uploaded_by_name: str
    uploaded_at: datetime


class CommentResponse(BaseModel):
    id: str
    incident_id: str
    author_id: str
    author_name: str
    author_role: str
    body: str
    is_internal: bool
    created_at: datetime


class ActivityResponse(BaseModel):
    id: str
    incident_id: str
    actor_id: Optional[str] = None
    actor_name: str
    action: str
    details: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class IncidentSummary(BaseModel):
    id: str
    ticket_ref: str
    title: str
    description: str
    category: str
    subcategory: str = ""
    priority: str
    severity: str
    status: str
    affected_system: str = ""
    error_message: str = ""
    tags: List[str] = Field(default_factory=list)
    reporter_id: str
    reporter_name: str
    reporter_email: str
    assignee_id: Optional[str] = None
    assignee_name: Optional[str] = None
    sla_due_at: datetime
    sla_breached: bool
    resolution_summary: Optional[str] = None
    resolution_steps: Optional[str] = None
    resolved_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None
    attachment_count: int = 0
    comment_count: int = 0
    created_at: datetime
    updated_at: datetime


class IncidentDetailResponse(IncidentSummary):
    attachments: List[AttachmentMeta] = Field(default_factory=list)
    comments: List[CommentResponse] = Field(default_factory=list)
    activities: List[ActivityResponse] = Field(default_factory=list)
