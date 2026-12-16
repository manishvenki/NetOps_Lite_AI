export type UserRole = 'Administrator' | 'IT Support Engineer' | 'Employee';

export interface User {
  id: string;
  full_name: string;
  email: string;
  role: UserRole;
  department: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface AuthResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in_minutes: number;
  user: User;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface IncidentSummary {
  id: string;
  ticket_ref: string;
  title: string;
  description: string;
  category: string;
  subcategory: string;
  priority: 'Low' | 'Medium' | 'High' | 'Critical';
  severity: 'Sev-4' | 'Sev-3' | 'Sev-2' | 'Sev-1';
  status: 'Open' | 'Assigned' | 'In Progress' | 'Pending' | 'Resolved' | 'Closed';
  affected_system: string;
  error_message: string;
  tags: string[];
  reporter_id: string;
  reporter_name: string;
  reporter_email: string;
  assignee_id: string | null;
  assignee_name: string | null;
  sla_due_at: string;
  sla_breached: boolean;
  resolution_summary: string | null;
  resolution_steps: string | null;
  resolved_at: string | null;
  closed_at: string | null;
  attachment_count: number;
  comment_count: number;
  created_at: string;
  updated_at: string;
}

export interface IncidentAttachment {
  id: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  uploaded_by: string;
  uploaded_by_name: string;
  uploaded_at: string;
}

export interface IncidentComment {
  id: string;
  incident_id: string;
  author_id: string;
  author_name: string;
  author_role: string;
  body: string;
  is_internal: boolean;
  created_at: string;
}

export interface IncidentActivity {
  id: string;
  incident_id: string;
  actor_id: string | null;
  actor_name: string;
  action: string;
  details: Record<string, unknown>;
  created_at: string;
}

export interface IncidentDetail extends IncidentSummary {
  attachments: IncidentAttachment[];
  comments: IncidentComment[];
  activities: IncidentActivity[];
}

export interface SimilarIncident {
  incident_id: string;
  ticket_ref: string;
  title: string;
  status: string;
  category: string;
  similarity_score: number;
  resolution_summary: string | null;
}

export interface IncidentAIAnalysis {
  id: string;
  incident_id: string;
  ticket_ref: string;
  analysis_type: string;
  review_status: 'pending_review' | 'accepted' | 'partially_accepted' | 'rejected';
  suggested_category: string;
  suggested_priority: string;
  suggested_severity: string;
  suggested_assignment_group: string;
  summary: string;
  troubleshooting_steps: string[];
  similar_incidents: SimilarIncident[];
  confidence_score: number;
  rationale: string;
  provider_used: string;
  model_used: string;
  redactions_applied: Record<string, number>;
  applied_fields: string[];
  reviewed_by: string | null;
  reviewed_at: string | null;
  created_at: string;
}

export interface RCAEvidenceItem {
  source_type: string;
  source_ref: string;
  excerpt: string;
  kind: 'observed_evidence' | 'retrieved_reference';
}

export interface RCAPotentialCause {
  hypothesis: string;
  likelihood: 'Low' | 'Medium' | 'High';
  supporting_evidence_refs: string[];
  distinction_note: string;
}

export interface RCAResponse {
  id: string;
  incident_id: string;
  ticket_ref: string;
  incident_summary: string;
  observed_evidence: RCAEvidenceItem[];
  potential_root_causes: RCAPotentialCause[];
  confidence_level: 'Low' | 'Medium' | 'High';
  confidence_score: number;
  uncertainty_notice: string;
  recommended_diagnostic_steps: string[];
  potential_resolution_steps: string[];
  resolution_confirmed: boolean;
  referenced_tickets: SimilarIncident[];
  referenced_documents: RAGCitation[];
  provider_used: string;
  model_used: string;
  redactions_applied: Record<string, number>;
  created_at: string;
}

export interface ErrorGroup {
  signature: string;
  severity: string;
  count: number;
  first_seen: string | null;
  last_seen: string | null;
  sample_message: string;
}

export interface StackTraceEntry {
  exception_type: string;
  line_start: number;
  frame_count: number;
  excerpt: string;
}

export interface AnomalyFinding {
  window_label: string;
  anomaly_score: number;
  is_anomaly: boolean;
  reasons: string[];
  metrics: Record<string, number>;
  classification: string;
  disclaimer: string;
}

export interface LogAnalysisSummary {
  id: string;
  filename: string;
  file_format: string;
  file_size_bytes: number;
  incident_id: string | null;
  status: string;
  total_lines: number;
  parsed_events: number;
  severity_counts: Record<string, number>;
  anomaly_count: number;
  error_group_count: number;
  stack_trace_count: number;
  uploaded_by: string;
  uploaded_by_name: string;
  created_at: string;
}

export interface LogAnalysisDetail extends LogAnalysisSummary {
  time_range_start: string | null;
  time_range_end: string | null;
  timeline_series: Array<{
    window: string;
    total: number;
    critical: number;
    error: number;
    warning: number;
    info: number;
  }>;
  error_groups: ErrorGroup[];
  repeated_errors: ErrorGroup[];
  stack_traces: StackTraceEntry[];
  anomalies: AnomalyFinding[];
  technical_summary: string;
  recommended_actions: string[];
  related_incidents: Array<{
    incident_id: string;
    ticket_ref: string;
    title: string;
    status: string;
    similarity_score: number;
  }>;
  redactions_applied: Record<string, number>;
  provider_used: string;
}

export interface ModelEvaluation {
  model_name: string;
  algorithm: string;
  dataset_name: string;
  total_windows: number;
  labeled_anomalies: number;
  predicted_anomalies: number;
  precision: number;
  recall: number;
  f1_score: number;
  accuracy: number;
  thresholds: Record<string, number>;
  evaluated_at: string;
}

export interface KnowledgeDocument {
  id: string;
  title: string;
  filename: string;
  file_format: string;
  category: string;
  description: string;
  tags: string[];
  access_roles: string[];
  chunk_count: number;
  file_size_bytes: number;
  uploaded_by: string;
  uploaded_by_name: string;
  created_at: string;
}

export interface RAGCitation {
  document_id: string;
  title: string;
  category: string;
  chunk_index: number;
  relevance_score: number;
  excerpt: string;
}

export interface RAGQueryResponse {
  query: string;
  answer: string;
  sufficient_evidence: boolean;
  citations: RAGCitation[];
  provider_used: string;
  model_used: string;
  notice: string | null;
}

export interface CopilotResponse {
  answer: string;
  tools_invoked: Array<{ tool_name: string; summary: string; record_count: number }>;
  referenced_incidents: Array<{
    id?: string;
    ticket_ref: string;
    title: string;
    status?: string;
    priority?: string;
  }>;
  referenced_documents: RAGCitation[];
  provider_used: string;
  model_used: string;
  safety_notice: string | null;
  timestamp: string;
}

export interface AnalyticsOverview {
  total_incidents: number;
  open_incidents: number;
  resolved_incidents: number;
  critical_incidents: number;
  avg_resolution_hours: number | null;
  sla_compliance_rate: number;
  sla_breached_count: number;
  total_log_jobs: number;
  total_anomalies_detected: number;
  total_knowledge_docs: number;
  category_distribution: Array<{ name: string; count: number }>;
  priority_distribution: Array<{ name: string; count: number }>;
  status_distribution: Array<{ name: string; count: number }>;
  monthly_trends: Array<{ month: string; created: number; resolved: number; critical: number }>;
  recurring_incidents: Array<{
    category: string;
    affected_system: string;
    count: number;
    latest_ticket_ref: string;
  }>;
  engineer_workload: Array<{
    engineer_id: string;
    engineer_name: string;
    open_count: number;
    in_progress_count: number;
    resolved_count: number;
    total_assigned: number;
  }>;
  ai_insights: Array<{ severity: string; title: string; detail: string }>;
  recent_activities: Array<{
    id: string;
    incident_id: string;
    actor_name: string;
    action: string;
    details: Record<string, unknown>;
    created_at: string;
  }>;
  generated_at: string;
}

export interface ReportSummary {
  id: string;
  report_ref: string;
  incident_id: string;
  ticket_ref: string;
  title: string;
  incident_status: string;
  priority: string;
  generated_by: string;
  generated_by_name: string;
  provider_used: string;
  created_at: string;
}

export interface ReportDetail extends ReportSummary {
  executive_summary: string;
  incident_details: Record<string, unknown>;
  timeline: Array<{ timestamp: string; actor: string; action: string; details: Record<string, unknown> }>;
  impact_assessment: string;
  supporting_evidence: string[];
  potential_root_cause: string;
  resolution_details: string;
  preventive_recommendations: string[];
}
