import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Activity,
  AlertTriangle,
  Cpu,
  FileCode2,
  ShieldCheck,
  Upload,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api, getErrorMessage } from '../api/client';
import type {
  IncidentSummary,
  LogAnalysisDetail,
  LogAnalysisSummary,
  ModelEvaluation,
  PaginatedResponse,
} from '../types';
import { EmptyState, ErrorState, PageSkeleton, SeverityBadge, formatDate } from '../components/UI';

export const LogIntelligencePage: React.FC = () => {
  const queryClient = useQueryClient();
  const [selectedJobId, setSelectedJobId] = useState<string>('');
  const [linkedIncidentId, setLinkedIncidentId] = useState<string>('');
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [showEval, setShowEval] = useState(false);

  const jobsQuery = useQuery({
    queryKey: ['log-jobs'],
    queryFn: async () =>
      (await api.get<PaginatedResponse<LogAnalysisSummary>>('/logs?page=1&page_size=25')).data,
  });

  const incidentsQuery = useQuery({
    queryKey: ['incidents-mini'],
    queryFn: async () =>
      (await api.get<PaginatedResponse<IncidentSummary>>('/incidents?page=1&page_size=40')).data,
  });

  useEffect(() => {
    if (!selectedJobId && jobsQuery.data?.items.length) {
      setSelectedJobId(jobsQuery.data.items[0].id);
    }
  }, [selectedJobId, jobsQuery.data]);

  const detailQuery = useQuery({
    queryKey: ['log-job-detail', selectedJobId],
    queryFn: async () => (await api.get<LogAnalysisDetail>(`/logs/${selectedJobId}`)).data,
    enabled: Boolean(selectedJobId),
  });

  const evalQuery = useQuery({
    queryKey: ['ml-model-evaluation'],
    queryFn: async () => (await api.get<ModelEvaluation>('/logs/model/evaluation')).data,
    enabled: showEval,
  });

  const uploadMutation = useMutation({
    mutationFn: async (file: File) => {
      const fd = new FormData();
      fd.append('file', file);
      if (linkedIncidentId) fd.append('incident_id', linkedIncidentId);
      return (await api.post<LogAnalysisDetail>('/logs/analyze', fd)).data;
    },
    onSuccess: (created) => {
      setUploadError(null);
      setSelectedJobId(created.id);
      queryClient.invalidateQueries({ queryKey: ['log-jobs'] });
      queryClient.invalidateQueries({ queryKey: ['analytics-overview'] });
    },
    onError: (err) => setUploadError(getErrorMessage(err)),
  });

  if (jobsQuery.isLoading) return <PageSkeleton rows={5} />;
  if (jobsQuery.isError) {
    return (
      <ErrorState
        message={getErrorMessage(jobsQuery.error)}
        onRetry={() => jobsQuery.refetch()}
      />
    );
  }

  const jobs = jobsQuery.data?.items || [];
  const detail = detailQuery.data;

  return (
    <div className="space-y-5">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-[#F8FAFC] tracking-tight">
            AI Log Intelligence & ML Anomaly Detection
          </h1>
          <p className="text-sm text-[#A1A1AA] mt-0.5">
            Deterministic parsing (.log, .txt, .csv), automatic secret redaction, stack trace
            extraction, and Scikit-learn Isolation Forest anomaly detection.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setShowEval((v) => !v)}
          className="btn-secondary"
        >
          <Cpu className="w-4 h-4 text-[#F43F5E]" />
          {showEval ? 'Hide ML Evaluation' : 'Inspect ML Model Evaluation'}
        </button>
      </div>

      {/* Optional Isolation Forest Evaluation Panel */}
      {showEval && (
        <div className="enterprise-card p-5 border-[#E11D48]/35">
          <h2 className="text-sm font-semibold text-[#F8FAFC] mb-1">
            Isolation Forest Benchmark Evaluation (Synthetic Operational Dataset)
          </h2>
          {evalQuery.isLoading ? (
            <p className="text-xs text-[#A1A1AA]">Evaluating Isolation Forest model...</p>
          ) : evalQuery.data ? (
            <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 mt-3">
              <div className="p-3 rounded-lg bg-[#111111] border border-[#292929]">
                <p className="text-[11px] text-[#A1A1AA]">Precision</p>
                <p className="text-lg font-semibold text-[#F8FAFC]">
                  {(evalQuery.data.precision * 100).toFixed(1)}%
                </p>
              </div>
              <div className="p-3 rounded-lg bg-[#111111] border border-[#292929]">
                <p className="text-[11px] text-[#A1A1AA]">Recall</p>
                <p className="text-lg font-semibold text-[#22C55E]">
                  {(evalQuery.data.recall * 100).toFixed(1)}%
                </p>
              </div>
              <div className="p-3 rounded-lg bg-[#111111] border border-[#292929]">
                <p className="text-[11px] text-[#A1A1AA]">F1 Score</p>
                <p className="text-lg font-semibold text-[#F43F5E]">
                  {(evalQuery.data.f1_score * 100).toFixed(1)}%
                </p>
              </div>
              <div className="p-3 rounded-lg bg-[#111111] border border-[#292929]">
                <p className="text-[11px] text-[#A1A1AA]">Accuracy</p>
                <p className="text-lg font-semibold text-[#F8FAFC]">
                  {(evalQuery.data.accuracy * 100).toFixed(1)}%
                </p>
              </div>
              <div className="p-3 rounded-lg bg-[#111111] border border-[#292929]">
                <p className="text-[11px] text-[#A1A1AA]">Eval Windows</p>
                <p className="text-lg font-semibold text-[#F8FAFC]">
                  {evalQuery.data.total_windows} ({evalQuery.data.labeled_anomalies} anomalous)
                </p>
              </div>
            </div>
          ) : null}
        </div>
      )}

      {/* Upload Bar */}
      <div className="enterprise-card p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex flex-col sm:flex-row sm:items-center gap-3 flex-1">
          <select
            aria-label="Optionally link log upload to an incident"
            value={linkedIncidentId}
            onChange={(e) => setLinkedIncidentId(e.target.value)}
            className="enterprise-input sm:w-80"
          >
            <option value="">Link to Incident (Optional)</option>
            {(incidentsQuery.data?.items || []).map((inc) => (
              <option key={inc.id} value={inc.id}>
                {inc.ticket_ref} — {inc.title.slice(0, 42)}
              </option>
            ))}
          </select>
          <span className="text-xs text-[#A1A1AA]">
            Max 10 MB · Secrets & tokens automatically redacted before AI summarization
          </span>
        </div>
        <label className="btn-primary cursor-pointer shrink-0">
          <Upload className="w-4 h-4" />
          {uploadMutation.isPending ? 'Parsing & Analyzing...' : 'Upload Log File (.log/.txt/.csv)'}
          <input
            type="file"
            accept=".log,.txt,.csv"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) uploadMutation.mutate(f);
              e.target.value = '';
            }}
          />
        </label>
      </div>

      {uploadError && (
        <div className="p-3 rounded-lg bg-[#EF4444]/10 border border-[#EF4444]/40 text-xs text-[#EF4444]">
          {uploadError}
        </div>
      )}

      {jobs.length === 0 ? (
        <EmptyState
          title="No log analyses yet"
          description="Upload an application .log, .txt, or .csv file to parse timestamps, group repeated errors, extract stack traces, and detect anomalies."
        />
      ) : (
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
          {/* Job History List */}
          <div className="xl:col-span-3 enterprise-card p-4 space-y-2 max-h-[760px] overflow-y-auto">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-[#A1A1AA] px-1 mb-2">
              Analyzed Log Jobs ({jobs.length})
            </h2>
            {jobs.map((job) => (
              <button
                key={job.id}
                type="button"
                onClick={() => setSelectedJobId(job.id)}
                className={`w-full text-left p-3 rounded-lg border transition-colors ${
                  job.id === selectedJobId
                    ? 'bg-[#E11D48]/15 border-[#E11D48]/50'
                    : 'bg-[#111111] border-[#292929] hover:bg-[#141414]'
                }`}
              >
                <p className="text-xs font-semibold text-[#F8FAFC] truncate">{job.filename}</p>
                <div className="flex items-center justify-between text-[11px] text-[#A1A1AA] mt-1">
                  <span>{job.parsed_events} events</span>
                  <span className={job.anomaly_count > 0 ? 'text-[#F59E0B] font-medium' : ''}>
                    {job.anomaly_count} anomalies
                  </span>
                </div>
                <p className="text-[10px] text-[#71717A] mt-1">{formatDate(job.created_at)}</p>
              </button>
            ))}
          </div>

          {/* Selected Job Detail */}
          <div className="xl:col-span-9 space-y-5">
            {detailQuery.isLoading || !detail ? (
              <PageSkeleton rows={4} />
            ) : (
              <>
                {/* Top Summary & Redaction Notice */}
                <div className="enterprise-card p-5 space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <h2 className="text-base font-semibold text-[#F8FAFC]">{detail.filename}</h2>
                      <p className="text-xs text-[#A1A1AA]">
                        {detail.parsed_events} events parsed across {detail.total_lines} lines ·
                        Uploaded by {detail.uploaded_by_name}
                      </p>
                    </div>
                    {Object.keys(detail.redactions_applied).length > 0 && (
                      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-[#22C55E]/10 border border-[#22C55E]/40 text-xs text-[#22C55E]">
                        <ShieldCheck className="w-3.5 h-3.5" />
                        Redacted:{' '}
                        {Object.entries(detail.redactions_applied)
                          .map(([k, v]) => `${k}(${v})`)
                          .join(', ')}
                      </span>
                    )}
                  </div>

                  <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
                    {['CRITICAL', 'ERROR', 'WARNING', 'INFO', 'DEBUG'].map((sev) => (
                      <div
                        key={sev}
                        className="p-3 rounded-lg bg-[#111111] border border-[#292929]"
                      >
                        <p className="text-[10px] font-mono text-[#A1A1AA]">{sev}</p>
                        <p className="text-xl font-semibold text-[#F8FAFC] mt-0.5 tabular-nums">
                          {detail.severity_counts[sev] || 0}
                        </p>
                      </div>
                    ))}
                  </div>

                  <div className="p-4 rounded-lg bg-[#111111] border border-[#292929] space-y-2">
                    <p className="text-xs font-semibold text-[#F8FAFC]">Technical Summary</p>
                    <p className="text-xs text-[#A1A1AA] leading-relaxed">
                      {detail.technical_summary}
                    </p>
                    {detail.recommended_actions.length > 0 && (
                      <ul className="pt-2 border-t border-[#292929] space-y-1 text-xs text-[#F8FAFC]/85 list-disc list-inside">
                        {detail.recommended_actions.map((a, i) => (
                          <li key={i}>{a}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                </div>

                {/* Timeline Error Spike Chart */}
                {detail.timeline_series.length > 0 && (
                  <div className="enterprise-card p-5">
                    <div className="flex items-center gap-2 mb-3">
                      <Activity className="w-4 h-4 text-[#E11D48]" />
                      <h3 className="text-sm font-semibold text-[#F8FAFC]">
                        Event Severity Timeline
                      </h3>
                    </div>
                    <div className="h-56">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={detail.timeline_series}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#292929" />
                          <XAxis dataKey="window" stroke="#A1A1AA" fontSize={11} />
                          <YAxis stroke="#A1A1AA" fontSize={11} allowDecimals={false} />
                          <Tooltip
                            contentStyle={{
                              backgroundColor: '#111111',
                              border: '1px solid #292929',
                              borderRadius: '8px',
                              color: '#F8FAFC',
                            }}
                          />
                          <Bar dataKey="critical" stackId="a" name="Critical" fill="#EF4444" />
                          <Bar dataKey="error" stackId="a" name="Error" fill="#E11D48" />
                          <Bar dataKey="warning" stackId="a" name="Warning" fill="#F59E0B" />
                          <Bar dataKey="info" stackId="a" name="Info" fill="#3F3F46" />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                )}

                {/* Isolation Forest Anomalies */}
                <div className="enterprise-card p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <AlertTriangle className="w-4 h-4 text-[#F59E0B]" />
                      <h3 className="text-sm font-semibold text-[#F8FAFC]">
                        Detected Statistical Anomalies ({detail.anomalies.length})
                      </h3>
                    </div>
                    <span className="text-[11px] text-[#A1A1AA]">
                      Statistical deviations ≠ confirmed security incidents
                    </span>
                  </div>
                  {detail.anomalies.length === 0 ? (
                    <p className="text-xs text-[#A1A1AA]">
                      No statistical anomalies flagged in this log file.
                    </p>
                  ) : (
                    <div className="space-y-2.5">
                      {detail.anomalies.map((anom, i) => (
                        <div
                          key={i}
                          className="p-3.5 rounded-lg bg-[#F59E0B]/5 border border-[#F59E0B]/35 space-y-1.5"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <span className="font-mono text-xs font-semibold text-[#F8FAFC]">
                              Window: {anom.window_label}
                            </span>
                            <span className="text-[11px] font-mono text-[#F59E0B]">
                              Score: {anom.anomaly_score} · {anom.classification}
                            </span>
                          </div>
                          <ul className="text-xs text-[#F8FAFC]/90 list-disc list-inside space-y-0.5">
                            {anom.reasons.map((r, ri) => (
                              <li key={ri}>{r}</li>
                            ))}
                          </ul>
                          <p className="text-[11px] text-[#A1A1AA]">{anom.disclaimer}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Error Groups & Stack Traces */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                  <div className="enterprise-card p-5 space-y-3">
                    <h3 className="text-sm font-semibold text-[#F8FAFC]">
                      Grouped & Repeated Errors ({detail.error_groups.length})
                    </h3>
                    <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
                      {detail.error_groups.map((grp, i) => (
                        <div
                          key={i}
                          className="p-3 rounded-lg bg-[#111111] border border-[#292929] space-y-1"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <SeverityBadge severity={grp.severity} />
                            <span className="text-xs font-mono text-[#F43F5E]">x{grp.count}</span>
                          </div>
                          <p className="font-mono text-xs text-[#F8FAFC] break-all">
                            {grp.signature}
                          </p>
                        </div>
                      ))}
                      {detail.error_groups.length === 0 && (
                        <p className="text-xs text-[#A1A1AA]">No error signatures detected.</p>
                      )}
                    </div>
                  </div>

                  <div className="enterprise-card p-5 space-y-3">
                    <div className="flex items-center gap-2">
                      <FileCode2 className="w-4 h-4 text-[#E11D48]" />
                      <h3 className="text-sm font-semibold text-[#F8FAFC]">
                        Stack Traces ({detail.stack_traces.length}) & Related Incidents
                      </h3>
                    </div>
                    <div className="space-y-2.5 max-h-72 overflow-y-auto pr-1">
                      {detail.stack_traces.map((st, i) => (
                        <div
                          key={i}
                          className="p-3 rounded-lg bg-[#090909] border border-[#292929]"
                        >
                          <p className="text-xs font-semibold text-[#F43F5E] mb-1">
                            {st.exception_type} (Line {st.line_start}, {st.frame_count} frames)
                          </p>
                          <pre className="text-[11px] font-mono text-[#A1A1AA] overflow-x-auto whitespace-pre-wrap">
                            {st.excerpt}
                          </pre>
                        </div>
                      ))}
                      {detail.related_incidents.length > 0 && (
                        <div className="pt-2 border-t border-[#292929] space-y-1.5">
                          <p className="text-xs font-semibold text-[#F8FAFC]">
                            Suggested Related Incidents
                          </p>
                          {detail.related_incidents.map((rel) => (
                            <Link
                              key={rel.incident_id}
                              to={`/incidents/${rel.incident_id}`}
                              className="flex items-center justify-between p-2 rounded bg-[#111111] hover:bg-[#181818] border border-[#292929] text-xs"
                            >
                              <span className="truncate text-[#F8FAFC]">
                                <span className="font-mono text-[#F43F5E] mr-1.5">
                                  {rel.ticket_ref}
                                </span>
                                {rel.title}
                              </span>
                              <span className="text-[11px] text-[#A1A1AA] ml-2 shrink-0">
                                {(rel.similarity_score * 100).toFixed(0)}%
                              </span>
                            </Link>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
