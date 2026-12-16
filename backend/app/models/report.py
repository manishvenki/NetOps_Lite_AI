from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ReportGenerateRequest(BaseModel):
    incident_id: str
    title: Optional[str] = Field(default=None, max_length=200)
    include_logs: bool = True
    include_rca: bool = True


class ReportSummary(BaseModel):
    id: str
    report_ref: str
    incident_id: str
    ticket_ref: str
    title: str
    incident_status: str
    priority: str
    generated_by: str
    generated_by_name: str
    provider_used: str
    created_at: datetime


class ReportDetailResponse(ReportSummary):
    executive_summary: str
    incident_details: Dict[str, Any]
    timeline: List[Dict[str, Any]] = Field(default_factory=list)
    impact_assessment: str
    supporting_evidence: List[str] = Field(default_factory=list)
    potential_root_cause: str
    resolution_details: str
    preventive_recommendations: List[str] = Field(default_factory=list)
