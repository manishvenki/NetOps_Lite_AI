from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ErrorGroup(BaseModel):
    signature: str
    severity: str
    count: int
    first_seen: Optional[str] = None
    last_seen: Optional[str] = None
    sample_message: str


class StackTraceEntry(BaseModel):
    exception_type: str
    line_start: int
    frame_count: int
    excerpt: str


class AnomalyFinding(BaseModel):
    window_label: str
    anomaly_score: float
    is_anomaly: bool
    reasons: List[str]
    metrics: Dict[str, float]
    classification: str = "statistical_anomaly"
    disclaimer: str = (
        "Statistical log anomaly detected by Isolation Forest / threshold analysis; "
        "not a confirmed security or outage incident until verified by an engineer."
    )


class RelatedIncidentSuggestion(BaseModel):
    incident_id: str
    ticket_ref: str
    title: str
    status: str
    similarity_score: float


class LogAnalysisSummary(BaseModel):
    id: str
    filename: str
    file_format: str
    file_size_bytes: int
    incident_id: Optional[str] = None
    status: str
    total_lines: int
    parsed_events: int
    severity_counts: Dict[str, int]
    anomaly_count: int
    error_group_count: int
    stack_trace_count: int
    uploaded_by: str
    uploaded_by_name: str
    created_at: datetime


class LogAnalysisDetailResponse(LogAnalysisSummary):
    time_range_start: Optional[str] = None
    time_range_end: Optional[str] = None
    timeline_series: List[Dict[str, Any]] = Field(default_factory=list)
    error_groups: List[ErrorGroup] = Field(default_factory=list)
    repeated_errors: List[ErrorGroup] = Field(default_factory=list)
    stack_traces: List[StackTraceEntry] = Field(default_factory=list)
    anomalies: List[AnomalyFinding] = Field(default_factory=list)
    technical_summary: str = ""
    recommended_actions: List[str] = Field(default_factory=list)
    related_incidents: List[RelatedIncidentSuggestion] = Field(default_factory=list)
    redactions_applied: Dict[str, int] = Field(default_factory=dict)
    provider_used: str = "heuristic"


class ModelEvaluationResponse(BaseModel):
    model_name: str
    algorithm: str
    dataset_name: str
    total_windows: int
    labeled_anomalies: int
    predicted_anomalies: int
    precision: float
    recall: float
    f1_score: float
    accuracy: float
    thresholds: Dict[str, Any]
    evaluated_at: datetime
