from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class DistributionItem(BaseModel):
    name: str
    count: int


class MonthlyTrendItem(BaseModel):
    month: str
    created: int
    resolved: int
    critical: int


class RecurringIssueItem(BaseModel):
    category: str
    affected_system: str
    count: int
    latest_ticket_ref: str


class EngineerWorkloadItem(BaseModel):
    engineer_id: str
    engineer_name: str
    open_count: int
    in_progress_count: int
    resolved_count: int
    total_assigned: int


class AnalyticsOverviewResponse(BaseModel):
    total_incidents: int
    open_incidents: int
    resolved_incidents: int
    critical_incidents: int
    avg_resolution_hours: Optional[float] = None
    sla_compliance_rate: float
    sla_breached_count: int
    total_log_jobs: int
    total_anomalies_detected: int
    total_knowledge_docs: int
    category_distribution: List[DistributionItem] = Field(default_factory=list)
    priority_distribution: List[DistributionItem] = Field(default_factory=list)
    status_distribution: List[DistributionItem] = Field(default_factory=list)
    monthly_trends: List[MonthlyTrendItem] = Field(default_factory=list)
    recurring_incidents: List[RecurringIssueItem] = Field(default_factory=list)
    engineer_workload: List[EngineerWorkloadItem] = Field(default_factory=list)
    ai_insights: List[Dict[str, Any]] = Field(default_factory=list)
    recent_activities: List[Dict[str, Any]] = Field(default_factory=list)
    generated_at: datetime
