import React, { useEffect, useState } from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  AlertTriangle,
  Check,
  CheckCircle2,
  Cpu,
  FileSearch,
  GitBranch,
  Info,
  ShieldAlert,
  Sparkles,
  X,
} from 'lucide-react';
import { api, getErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';
import type {
  IncidentAIAnalysis,
  IncidentSummary,
  LogAnalysisSummary,
  PaginatedResponse,
  RCAResponse,
} from '../types';
import {
  EmptyState,
  ErrorState,
  PageSkeleton,
  PriorityBadge,
  StatusBadge,
  formatDate,
} from '../components/UI';

export const AIIncidentAnalysisPage: React.FC = () => {
  const { isStaff } = useAuth();
  const queryClient = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();
  const [selectedIncidentId, setSelectedIncidentId] = useState(searchParams.get('incidentId') || '');
  const [selectedLogIds, setSelectedLogIds] = useState<string[]>([]);
  const [acceptCat, setAcceptCat] = useState(true);
  const [acceptPrio, setAcceptPrio] = useState(true);
  const [acceptSev, setAcceptSev] = useState(true);
  const [reviewNotes, setReviewNotes] = useState('');
  const [banner, setBanner] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  const incidentsQuery = useQuery({
    queryKey: ['incidents-picker'],
    queryFn: async () =>
      (await api.get<PaginatedResponse<IncidentSummary>>('/incidents?page=1&page_size=50')).data,
  });

  const logsQuery = useQuery({
    queryKey: ['logs-picker'],
    queryFn: async () =>
      (await api.get<PaginatedResponse<LogAnalysisSummary>>('/logs?page=1&page_size=25')).data,
  });

  useEffect(() => {
    if (!selectedIncidentId && incidentsQuery.data?.items.length) {
      setSelectedIncidentId(incidentsQuery.data.items[0].id);
    }
  }, [selectedIncidentId, incidentsQuery.data]);

  const analysesQuery = useQuery({
    queryKey: ['ai-analyses', selectedIncidentId],
    queryFn: async () =>
      (await api.get<IncidentAIAnalysis[]>(`/ai/incidents/${selectedIncidentId}/analyses`)).data,
    enabled: Boolean(selectedIncidentId),
  });

  const rcaListQuery = useQuery({
    queryKey: ['ai-rca-list', selectedIncidentId],
    queryFn: async () =>
      (await api.get<RCAResponse[]>(`/ai/incidents/${selectedIncidentId}/rca`)).data,
    enabled: Boolean(selectedIncidentId),
  });

  const triageMutation = useMutation({
    mutationFn: async () =>
      (await api.post<IncidentAIAnalysis>(`/ai/incidents/${selectedIncidentId}/analyze`)).data,
    onSuccess: () => {
      setBanner({
        type: 'ok',
        text: 'AI Triage generated. Review recommendations below before accepting any ticket changes.',
      });
      queryClient.invalidateQueries({ queryKey: ['ai-analyses', selectedIncidentId] });
    },
    onError: (err) => setBanner({ type: 'err', text: getErrorMessage(err) }),
  });

  const reviewMutation = useMutation({
    mutationFn: async ({ analysisId, decision }: { analysisId: string; decision: 'accept' | 'reject' }) =>
      (
        await api.post<IncidentAIAnalysis>(`/ai/incidents/analyses/${analysisId}/review`, {
          decision,
          accept_category: acceptCat,
          accept_priority: acceptPrio,
          accept_severity: acceptSev,
          notes: reviewNotes,
        })
      ).data,
    onSuccess: (res) => {
      setBanner({
        type: 'ok',
        text:
          res.review_status === 'rejected'
            ? 'Recommendation rejected. Ticket fields remain unchanged.'
            : `Applied ${res.applied_fields.join(', ')} to ${res.ticket_ref}.`,
      });
      setReviewNotes('');
      queryClient.invalidateQueries({ queryKey: ['ai-analyses', selectedIncidentId] });
      queryClient.invalidateQueries({ queryKey: ['incidents-picker'] });
    },
    onError: (err) => setBanner({ type: 'err', text: getErrorMessage(err) }),
  });

  const rcaMutation = useMutation({
    mutationFn: async () =>
      (
        await api.post<RCAResponse>('/ai/incidents/rca', {
          incident_id: selectedIncidentId,
          log_job_ids: selectedLogIds,
          include_knowledge_base: true,
          include_similar_tickets: true,
        })
      ).data,
    onSuccess: () => {
      setBanner({
        type: 'ok',
        text: 'Evidence-based Root Cause Analysis generated. Observed evidence is separated from AI hypotheses.',
      });
      queryClient.invalidateQueries({ queryKey: ['ai-rca-list', selectedIncidentId] });
    },
    onError: (err) => setBanner({ type: 'err', text: getErrorMessage(err) }),
  });

  if (incidentsQuery.isLoading) return <PageSkeleton rows={5} />;
  if (incidentsQuery.isError) {
    return (
      <ErrorState
        message={getErrorMessage(incidentsQuery.error)}
        onRetry={() => incidentsQuery.refetch()}
      />
    );
  }

  const incidents = incidentsQuery.data?.items || [];
  const selectedIncident = incidents.find((i) => i.id === selectedIncidentId);
  const latestTriage = analysesQuery.data?.[0];
  const latestRCA = rcaListQuery.data?.[0];

  const toggleLog = (lid: string) => {
    setSelectedLogIds((prev) =>
      prev.includes(lid) ? prev.filter((x) => x !== lid) : [...prev, lid]
    );
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-[#F8FAFC] tracking-tight">
            AI Incident Intelligence & Root Cause Analysis
          </h1>
          <p className="text-sm text-[#A1A1AA] mt-0.5">
            Structured AI classification, duplicate similarity detection, and evidence-grounded RCA.
            AI never silently modifies tickets.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            aria-label="Select incident to analyze"
            value={selectedIncidentId}
            onChange={(e) => {
              setSelectedIncidentId(e.target.value);
              setSearchParams({ incidentId: e.target.value });
            }}
            className="enterprise-input w-72"
          >
            {incidents.map((inc) => (
              <option key={inc.id} value={inc.id}>
                {inc.ticket_ref} — {inc.title.slice(0, 48)}
              </option>
            ))}
          </select>
          <button
            type="button"
            disabled={!selectedIncidentId || triageMutation.isPending}
            onClick={() => triageMutation.mutate()}
            className="btn-primary"
          >
            <Sparkles className="w-4 h-4" />
            {triageMutation.isPending ? 'Running Triage...' : 'Run AI Triage'}
          </button>
          <button
            type="button"
            disabled={!selectedIncidentId || rcaMutation.isPending}
            onClick={() => rcaMutation.mutate()}
            className="btn-secondary"
          >
            <FileSearch className="w-4 h-4 text-[#F43F5E]" />
            {rcaMutation.isPending ? 'Analyzing...' : 'Run Evidence RCA'}
          </button>
        </div>
      </div>

      {banner && (
        <div
          className={`p-3.5 rounded-lg border text-xs flex items-center justify-between ${
            banner.type === 'ok'
              ? 'bg-[#22C55E]/10 border-[#22C55E]/40 text-[#22C55E]'
              : 'bg-[#EF4444]/10 border-[#EF4444]/40 text-[#EF4444]'
          }`}
        >
          <span>{banner.text}</span>
          <button type="button" onClick={() => setBanner(null)} aria-label="Dismiss">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {!selectedIncident ? (
        <EmptyState
          title="No incidents available"
          description="Create an incident ticket first to run AI classification and Root Cause Analysis."
        />
      ) : (
        <>
          {/* Selected Incident Context Bar */}
          <div className="enterprise-card p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <Link
                  to={`/incidents/${selectedIncident.id}`}
                  className="font-mono text-xs font-semibold text-[#F43F5E] hover:underline"
                >
                  {selectedIncident.ticket_ref}
                </Link>
                <StatusBadge status={selectedIncident.status} />
                <PriorityBadge priority={selectedIncident.priority} />
                <span className="text-xs text-[#A1A1AA]">{selectedIncident.category}</span>
              </div>
              <h2 className="text-base font-semibold text-[#F8FAFC]">{selectedIncident.title}</h2>
              <p className="text-xs text-[#A1A1AA] line-clamp-2">{selectedIncident.description}</p>
            </div>
            {(logsQuery.data?.items.length || 0) > 0 && (
              <div className="lg:w-72 shrink-0">
                <p className="text-[11px] uppercase tracking-wider text-[#A1A1AA] mb-1.5">
                  Attach Log Jobs to RCA ({selectedLogIds.length} selected)
                </p>
                <div className="max-h-24 overflow-y-auto space-y-1 pr-1">
                  {logsQuery.data!.items.slice(0, 6).map((lj) => (
                    <label
                      key={lj.id}
                      className="flex items-center gap-2 text-xs text-[#A1A1AA] cursor-pointer"
                    >
                      <input
                        type="checkbox"
                        checked={selectedLogIds.includes(lj.id)}
                        onChange={() => toggleLog(lj.id)}
                        className="accent-[#E11D48]"
                      />
                      <span className="truncate">{lj.filename}</span>
                    </label>
                  ))}
                </div>
              </div>
            )}
          </div>

          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
            {/* AI Incident Triage Panel */}
            <div className="xl:col-span-6 space-y-4">
              <div className="enterprise-card p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Cpu className="w-4 h-4 text-[#E11D48]" />
                    <h2 className="text-sm font-semibold text-[#F8FAFC]">
                      AI Triage & Classification
                    </h2>
                  </div>
                  {latestTriage && (
                    <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-[#111111] border border-[#292929] text-[#A1A1AA]">
                      {latestTriage.provider_used} · {(latestTriage.confidence_score * 100).toFixed(0)}% conf
                    </span>
                  )}
                </div>

                {!latestTriage ? (
                  <p className="text-sm text-[#A1A1AA] py-6 text-center">
                    Click <strong>Run AI Triage</strong> to generate category, priority, summary,
                    troubleshooting steps, and duplicate ticket similarity matches.
                  </p>
                ) : (
                  <div className="space-y-4">
                    <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                      <div className="p-3 rounded-lg bg-[#111111] border border-[#292929]">
                        <p className="text-[11px] text-[#A1A1AA]">Suggested Category</p>
                        <p className="text-xs font-semibold text-[#F8FAFC] mt-1">
                          {latestTriage.suggested_category}
                        </p>
                      </div>
                      <div className="p-3 rounded-lg bg-[#111111] border border-[#292929]">
                        <p className="text-[11px] text-[#A1A1AA]">Suggested Priority</p>
                        <div className="mt-1">
                          <PriorityBadge priority={latestTriage.suggested_priority} />
                        </div>
                      </div>
                      <div className="p-3 rounded-lg bg-[#111111] border border-[#292929]">
                        <p className="text-[11px] text-[#A1A1AA]">Suggested Team</p>
                        <p className="text-xs font-semibold text-[#F8FAFC] mt-1">
                          {latestTriage.suggested_assignment_group}
                        </p>
                      </div>
                    </div>

                    <div className="p-3.5 rounded-lg bg-[#111111] border border-[#292929] space-y-2">
                      <p className="text-xs font-semibold text-[#F8FAFC]">AI Summary</p>
                      <p className="text-xs text-[#A1A1AA] leading-relaxed">{latestTriage.summary}</p>
                      <p className="text-[11px] text-[#71717A] pt-1">{latestTriage.rationale}</p>
                    </div>

                    <div>
                      <p className="text-xs font-semibold text-[#F8FAFC] mb-2">
                        Suggested Troubleshooting Approach
                      </p>
                      <ol className="space-y-1.5 list-decimal list-inside text-xs text-[#A1A1AA]">
                        {latestTriage.troubleshooting_steps.map((step, i) => (
                          <li key={i} className="leading-relaxed">
                            {step}
                          </li>
                        ))}
                      </ol>
                    </div>

                    {/* Human Review Controls */}
                    <div className="p-4 rounded-lg bg-[#141414] border border-[#E11D48]/35 space-y-3">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-semibold text-[#F8FAFC]">
                          Human Review Gate
                        </span>
                        <span className="text-[11px] font-mono uppercase px-2 py-0.5 rounded bg-[#181818] border border-[#292929] text-[#F43F5E]">
                          {latestTriage.review_status.replace(/_/g, ' ')}
                        </span>
                      </div>

                      {latestTriage.review_status === 'pending_review' && isStaff ? (
                        <>
                          <div className="flex flex-wrap gap-4 text-xs text-[#A1A1AA]">
                            <label className="inline-flex items-center gap-1.5">
                              <input
                                type="checkbox"
                                checked={acceptCat}
                                onChange={(e) => setAcceptCat(e.target.checked)}
                                className="accent-[#E11D48]"
                              />
                              Category
                            </label>
                            <label className="inline-flex items-center gap-1.5">
                              <input
                                type="checkbox"
                                checked={acceptPrio}
                                onChange={(e) => setAcceptPrio(e.target.checked)}
                                className="accent-[#E11D48]"
                              />
                              Priority
                            </label>
                            <label className="inline-flex items-center gap-1.5">
                              <input
                                type="checkbox"
                                checked={acceptSev}
                                onChange={(e) => setAcceptSev(e.target.checked)}
                                className="accent-[#E11D48]"
                              />
                              Severity
                            </label>
                          </div>
                          <input
                            type="text"
                            value={reviewNotes}
                            onChange={(e) => setReviewNotes(e.target.value)}
                            placeholder="Optional review note for audit trail..."
                            className="enterprise-input text-xs"
                          />
                          <div className="flex items-center gap-2">
                            <button
                              type="button"
                              disabled={reviewMutation.isPending}
                              onClick={() =>
                                reviewMutation.mutate({
                                  analysisId: latestTriage.id,
                                  decision: 'accept',
                                })
                              }
                              className="btn-primary text-xs py-2"
                            >
                              <Check className="w-3.5 h-3.5" /> Accept & Apply Selected
                            </button>
                            <button
                              type="button"
                              disabled={reviewMutation.isPending}
                              onClick={() =>
                                reviewMutation.mutate({
                                  analysisId: latestTriage.id,
                                  decision: 'reject',
                                })
                              }
                              className="btn-secondary text-xs py-2"
                            >
                              <X className="w-3.5 h-3.5" /> Reject
                            </button>
                          </div>
                        </>
                      ) : (
                        <p className="text-xs text-[#A1A1AA]">
                          {latestTriage.reviewed_by
                            ? `Reviewed by ${latestTriage.reviewed_by} on ${formatDate(latestTriage.reviewed_at)}.`
                            : 'Only IT Support Engineers or Administrators can apply recommendations to tickets.'}
                        </p>
                      )}
                    </div>

                    {/* Similar Tickets */}
                    {latestTriage.similar_incidents.length > 0 && (
                      <div>
                        <p className="text-xs font-semibold text-[#F8FAFC] mb-2 flex items-center gap-1.5">
                          <GitBranch className="w-3.5 h-3.5 text-[#E11D48]" />
                          Duplicate / Similar Historical Tickets
                        </p>
                        <div className="space-y-2">
                          {latestTriage.similar_incidents.map((sim) => (
                            <Link
                              key={sim.incident_id}
                              to={`/incidents/${sim.incident_id}`}
                              className="block p-3 rounded-lg bg-[#111111] hover:bg-[#141414] border border-[#292929] transition-colors"
                            >
                              <div className="flex items-center justify-between gap-2">
                                <span className="font-mono text-xs text-[#F43F5E]">
                                  {sim.ticket_ref}
                                </span>
                                <span className="text-[11px] text-[#A1A1AA]">
                                  {(sim.similarity_score * 100).toFixed(0)}% match · {sim.status}
                                </span>
                              </div>
                              <p className="text-xs text-[#F8FAFC] mt-1">{sim.title}</p>
                              {sim.resolution_summary && (
                                <p className="text-[11px] text-[#22C55E] mt-1 line-clamp-2">
                                  Resolution: {sim.resolution_summary}
                                </p>
                              )}
                            </Link>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>

            {/* Evidence-Based Root Cause Analysis Panel */}
            <div className="xl:col-span-6 space-y-4">
              <div className="enterprise-card p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <ShieldAlert className="w-4 h-4 text-[#E11D48]" />
                    <h2 className="text-sm font-semibold text-[#F8FAFC]">
                      Evidence-Based Root Cause Analysis
                    </h2>
                  </div>
                  {latestRCA && (
                    <span
                      className={`text-xs font-medium px-2.5 py-0.5 rounded border ${
                        latestRCA.confidence_level === 'High'
                          ? 'bg-[#22C55E]/15 text-[#22C55E] border-[#22C55E]/40'
                          : latestRCA.confidence_level === 'Medium'
                          ? 'bg-[#F59E0B]/15 text-[#F59E0B] border-[#F59E0B]/40'
                          : 'bg-[#EF4444]/15 text-[#EF4444] border-[#EF4444]/40'
                      }`}
                    >
                      {latestRCA.confidence_level} Confidence ({(latestRCA.confidence_score * 100).toFixed(0)}%)
                    </span>
                  )}
                </div>

                {!latestRCA ? (
                  <p className="text-sm text-[#A1A1AA] py-6 text-center">
                    Click <strong>Run Evidence RCA</strong> to correlate this incident with attached
                    logs, similar tickets, and authorized Knowledge Base articles.
                  </p>
                ) : (
                  <div className="space-y-4">
                    {/* Uncertainty & Confirmation Notice */}
                    <div className="p-3.5 rounded-lg bg-[#F59E0B]/10 border border-[#F59E0B]/35 flex items-start gap-2.5 text-xs text-[#F59E0B]">
                      <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                      <div>
                        <p className="font-semibold">
                          Resolution Confirmed: {latestRCA.resolution_confirmed ? 'Yes' : 'Not Yet Confirmed'}
                        </p>
                        <p className="mt-0.5 text-[#F8FAFC]/85">{latestRCA.uncertainty_notice}</p>
                      </div>
                    </div>

                    <p className="text-xs text-[#A1A1AA] leading-relaxed">
                      {latestRCA.incident_summary}
                    </p>

                    {/* Observed Evidence (Strictly separated from inference) */}
                    <div>
                      <p className="text-xs font-semibold text-[#F8FAFC] mb-2 flex items-center gap-1.5">
                        <CheckCircle2 className="w-3.5 h-3.5 text-[#22C55E]" />
                        Observed Evidence & Retrieved References ({latestRCA.observed_evidence.length})
                      </p>
                      <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
                        {latestRCA.observed_evidence.map((ev, i) => (
                          <div
                            key={i}
                            className="p-3 rounded-lg bg-[#111111] border border-[#292929] text-xs"
                          >
                            <div className="flex items-center justify-between gap-2 mb-1">
                              <span className="font-mono text-[#F43F5E]">{ev.source_ref}</span>
                              <span className="text-[10px] uppercase px-1.5 py-0.5 rounded bg-[#181818] border border-[#292929] text-[#A1A1AA]">
                                {ev.kind.replace(/_/g, ' ')}
                              </span>
                            </div>
                            <p className="text-[#A1A1AA] leading-relaxed">{ev.excerpt}</p>
                          </div>
                        ))}
                      </div>
                    </div>

                    {/* AI-Inferred Potential Root Causes */}
                    <div>
                      <p className="text-xs font-semibold text-[#F8FAFC] mb-2 flex items-center gap-1.5">
                        <Info className="w-3.5 h-3.5 text-[#F43F5E]" />
                        Potential Root Causes (AI Inference — Unverified Hypotheses)
                      </p>
                      <div className="space-y-2.5">
                        {latestRCA.potential_root_causes.map((cause, i) => (
                          <div
                            key={i}
                            className="p-3.5 rounded-lg bg-[#141414] border border-[#E11D48]/30 space-y-1.5"
                          >
                            <div className="flex items-start justify-between gap-2">
                              <p className="text-xs font-medium text-[#F8FAFC]">
                                {cause.hypothesis}
                              </p>
                              <span className="text-[11px] font-mono text-[#F43F5E] shrink-0">
                                {cause.likelihood}
                              </span>
                            </div>
                            <p className="text-[11px] text-[#71717A]">{cause.distinction_note}</p>
                          </div>
                        ))}
                      </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                      <div className="p-3.5 rounded-lg bg-[#111111] border border-[#292929]">
                        <p className="text-xs font-semibold text-[#F8FAFC] mb-2">
                          Recommended Diagnostics
                        </p>
                        <ul className="space-y-1.5 text-xs text-[#A1A1AA] list-disc list-inside">
                          {latestRCA.recommended_diagnostic_steps.map((s, i) => (
                            <li key={i}>{s}</li>
                          ))}
                        </ul>
                      </div>
                      <div className="p-3.5 rounded-lg bg-[#111111] border border-[#292929]">
                        <p className="text-xs font-semibold text-[#F8FAFC] mb-2">
                          Potential Resolution Path
                        </p>
                        <ul className="space-y-1.5 text-xs text-[#A1A1AA] list-disc list-inside">
                          {latestRCA.potential_resolution_steps.map((s, i) => (
                            <li key={i}>{s}</li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
