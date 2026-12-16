from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

from app.models.incident import IncidentCategory, IncidentPriority, IncidentSeverity


class SimilarIncidentMatch(BaseModel):
    incident_id: str
    ticket_ref: str
    title: str
    status: str
    category: str
    similarity_score: float = Field(..., ge=0.0, le=1.0)
    resolution_summary: Optional[str] = None


class IncidentClassificationOutput(BaseModel):
    suggested_category: IncidentCategory
    suggested_priority: IncidentPriority
    suggested_severity: IncidentSeverity
    suggested_assignment_group: str = Field(..., min_length=2, max_length=120)
    summary: str = Field(..., min_length=10, max_length=1500)
    troubleshooting_steps: List[str] = Field(default_factory=list, min_length=1, max_length=10)
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    rationale: str = Field(..., min_length=5, max_length=1500)


class IncidentAIAnalysisResponse(BaseModel):
    id: str
    incident_id: str
    ticket_ref: str
    analysis_type: str = "incident_triage"
    review_status: Literal["pending_review", "accepted", "partially_accepted", "rejected"] = "pending_review"
    suggested_category: str
    suggested_priority: str
    suggested_severity: str
    suggested_assignment_group: str
    summary: str
    troubleshooting_steps: List[str]
    similar_incidents: List[SimilarIncidentMatch] = Field(default_factory=list)
    confidence_score: float
    rationale: str
    provider_used: str
    model_used: str
    redactions_applied: Dict[str, int] = Field(default_factory=dict)
    applied_fields: List[str] = Field(default_factory=list)
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime


class ReviewRecommendationRequest(BaseModel):
    decision: Literal["accept", "reject"]
    accept_category: bool = True
    accept_priority: bool = True
    accept_severity: bool = True
    notes: str = Field(default="", max_length=1000)


class RCAEvidenceItem(BaseModel):
    source_type: Literal["incident_description", "error_message", "log_analysis", "historical_ticket", "knowledge_base"]
    source_ref: str
    excerpt: str
    kind: Literal["observed_evidence", "retrieved_reference"]


class RCAPotentialCause(BaseModel):
    hypothesis: str
    likelihood: Literal["Low", "Medium", "High"]
    supporting_evidence_refs: List[str] = Field(default_factory=list)
    distinction_note: str = "AI-inferred hypothesis based on available evidence; requires engineer verification."


class RCARequest(BaseModel):
    incident_id: str
    log_job_ids: List[str] = Field(default_factory=list)
    include_knowledge_base: bool = True
    include_similar_tickets: bool = True


class RCAResponse(BaseModel):
    id: str
    incident_id: str
    ticket_ref: str
    analysis_type: str = "root_cause_analysis"
    incident_summary: str
    observed_evidence: List[RCAEvidenceItem]
    potential_root_causes: List[RCAPotentialCause]
    confidence_level: Literal["Low", "Medium", "High"]
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    uncertainty_notice: str
    recommended_diagnostic_steps: List[str]
    potential_resolution_steps: List[str]
    resolution_confirmed: bool = False
    referenced_tickets: List[Dict[str, Any]] = Field(default_factory=list)
    referenced_documents: List[Dict[str, Any]] = Field(default_factory=list)
    provider_used: str
    model_used: str
    redactions_applied: Dict[str, int] = Field(default_factory=dict)
    created_at: datetime
