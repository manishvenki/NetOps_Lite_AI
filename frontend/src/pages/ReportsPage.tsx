import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Download, FileText, Plus } from 'lucide-react';
import { api, getErrorMessage } from '../api/client';
import type {
  IncidentSummary,
  PaginatedResponse,
  ReportDetail,
  ReportSummary,
} from '../types';
import {
  EmptyState,
  ErrorState,
  PageSkeleton,
  PriorityBadge,
  StatusBadge,
  formatDate,
} from '../components/UI';

export const ReportsPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [searchParams] = useSearchParams();
  const [targetIncidentId, setTargetIncidentId] = useState(searchParams.get('incidentId') || '');
  const [selectedReportId, setSelectedReportId] = useState('');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const incidentsQuery = useQuery({
    queryKey: ['report-incidents'],
    queryFn: async () =>
      (await api.get<PaginatedResponse<IncidentSummary>>('/incidents?page=1&page_size=50')).data,
  });

  const reportsQuery = useQuery({
    queryKey: ['reports-list'],
    queryFn: async () =>
      (await api.get<PaginatedResponse<ReportSummary>>('/reports?page=1&page_size=30')).data,
  });

  useEffect(() => {
    if (!targetIncidentId && incidentsQuery.data?.items.length) {
      setTargetIncidentId(incidentsQuery.data.items[0].id);
    }
  }, [targetIncidentId, incidentsQuery.data]);

  useEffect(() => {
    if (!selectedReportId && reportsQuery.data?.items.length) {
      setSelectedReportId(reportsQuery.data.items[0].id);
    }
  }, [selectedReportId, reportsQuery.data]);

  const detailQuery = useQuery({
    queryKey: ['report-detail', selectedReportId],
    queryFn: async () => (await api.get<ReportDetail>(`/reports/${selectedReportId}`)).data,
    enabled: Boolean(selectedReportId),
  });

  const generateMutation = useMutation({
    mutationFn: async () =>
      (
        await api.post<ReportDetail>('/reports/generate', {
          incident_id: targetIncidentId,
          include_logs: true,
          include_rca: true,
        })
      ).data,
    onSuccess: (created) => {
      setErrorMsg(null);
      setSelectedReportId(created.id);
      queryClient.invalidateQueries({ queryKey: ['reports-list'] });
    },
    onError: (err) => setErrorMsg(getErrorMessage(err)),
  });

  const handleDownloadPdf = async (reportId: string, reportRef: string) => {
    try {
      const res = await api.get(`/reports/${reportId}/pdf`, { responseType: 'blob' });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${reportRef}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setErrorMsg(getErrorMessage(err, 'Failed to export PDF'));
    }
  };

  if (reportsQuery.isLoading) return <PageSkeleton rows={5} />;
  if (reportsQuery.isError) {
    return (
      <ErrorState
        message={getErrorMessage(reportsQuery.error)}
        onRetry={() => reportsQuery.refetch()}
      />
    );
  }

  const reports = reportsQuery.data?.items || [];
  const detail = detailQuery.data;

  return (
    <div className="space-y-5">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-[#F8FAFC] tracking-tight">
            AI Incident Reports & PDF Export
          </h1>
          <p className="text-sm text-[#A1A1AA] mt-0.5">
            Generate structured post-incident reports strictly grounded in verified ticket records,
            timelines, logs, and RCA evidence.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            aria-label="Select incident for report"
            value={targetIncidentId}
            onChange={(e) => setTargetIncidentId(e.target.value)}
            className="enterprise-input w-72"
          >
            {(incidentsQuery.data?.items || []).map((inc) => (
              <option key={inc.id} value={inc.id}>
                {inc.ticket_ref} — {inc.title.slice(0, 40)}
              </option>
            ))}
          </select>
          <button
            type="button"
            disabled={!targetIncidentId || generateMutation.isPending}
            onClick={() => generateMutation.mutate()}
            className="btn-primary"
          >
            <Plus className="w-4 h-4" />
            {generateMutation.isPending ? 'Generating...' : 'Generate Report'}
          </button>
        </div>
      </div>

      {errorMsg && (
        <div className="p-3 rounded-lg bg-[#EF4444]/10 border border-[#EF4444]/40 text-xs text-[#EF4444]">
          {errorMsg}
        </div>
      )}

      {reports.length === 0 ? (
        <EmptyState
          title="No reports generated yet"
          description="Select an incident above and click Generate Report to compile an exportable PDF report."
        />
      ) : (
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
          {/* Reports Sidebar */}
          <div className="xl:col-span-4 enterprise-card p-4 space-y-2 max-h-[720px] overflow-y-auto">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-[#A1A1AA] px-1 mb-2">
              Generated Reports ({reports.length})
            </h2>
            {reports.map((rep) => (
              <button
                key={rep.id}
                type="button"
                onClick={() => setSelectedReportId(rep.id)}
                className={`w-full text-left p-3.5 rounded-lg border transition-colors ${
                  rep.id === selectedReportId
                    ? 'bg-[#E11D48]/15 border-[#E11D48]/50'
                    : 'bg-[#111111] border-[#292929] hover:bg-[#141414]'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs text-[#F43F5E]">{rep.report_ref}</span>
                  <PriorityBadge priority={rep.priority} />
                </div>
                <p className="text-xs font-medium text-[#F8FAFC] mt-1 line-clamp-1">{rep.title}</p>
                <p className="text-[11px] text-[#71717A] mt-1">
                  {rep.ticket_ref} · {formatDate(rep.created_at)}
                </p>
              </button>
            ))}
          </div>

          {/* Selected Report Viewer */}
          <div className="xl:col-span-8">
            {detailQuery.isLoading || !detail ? (
              <PageSkeleton rows={5} />
            ) : (
              <div className="enterprise-card p-6 space-y-5">
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4 pb-4 border-b border-[#292929]">
                  <div>
                    <div className="flex items-center gap-2">
                      <FileText className="w-4 h-4 text-[#E11D48]" />
                      <span className="font-mono text-xs text-[#F43F5E]">{detail.report_ref}</span>
                      <StatusBadge status={detail.incident_status} />
                      <PriorityBadge priority={detail.priority} />
                    </div>
                    <h2 className="text-lg font-semibold text-[#F8FAFC] mt-1.5">{detail.title}</h2>
                    <p className="text-xs text-[#A1A1AA] mt-0.5">
                      Generated by {detail.generated_by_name} on {formatDate(detail.created_at)} ·
                      Engine: {detail.provider_used}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleDownloadPdf(detail.id, detail.report_ref)}
                    className="btn-primary shrink-0"
                  >
                    <Download className="w-4 h-4" /> Export PDF
                  </button>
                </div>

                <div className="space-y-4 text-sm">
                  <section>
                    <h3 className="text-xs uppercase tracking-wider text-[#F43F5E] font-semibold mb-1.5">
                      Executive Summary
                    </h3>
                    <p className="text-[#F8FAFC]/90 leading-relaxed">{detail.executive_summary}</p>
                  </section>

                  <section className="p-4 rounded-lg bg-[#111111] border border-[#292929]">
                    <h3 className="text-xs uppercase tracking-wider text-[#A1A1AA] font-semibold mb-1.5">
                      Impact Assessment
                    </h3>
                    <p className="text-xs text-[#F8FAFC]">{detail.impact_assessment}</p>
                  </section>

                  <section>
                    <h3 className="text-xs uppercase tracking-wider text-[#A1A1AA] font-semibold mb-1.5">
                      Supporting Evidence
                    </h3>
                    <ul className="space-y-1.5 text-xs text-[#A1A1AA] list-disc list-inside">
                      {detail.supporting_evidence.map((ev, i) => (
                        <li key={i}>{ev}</li>
                      ))}
                    </ul>
                  </section>

                  <section>
                    <h3 className="text-xs uppercase tracking-wider text-[#A1A1AA] font-semibold mb-1.5">
                      Potential Root Cause
                    </h3>
                    <p className="text-xs text-[#A1A1AA] leading-relaxed">
                      {detail.potential_root_cause}
                    </p>
                  </section>

                  <section className="p-4 rounded-lg bg-[#111111] border border-[#292929]">
                    <h3 className="text-xs uppercase tracking-wider text-[#A1A1AA] font-semibold mb-1.5">
                      Resolution Details
                    </h3>
                    <p className="text-xs text-[#F8FAFC] whitespace-pre-wrap">
                      {detail.resolution_details}
                    </p>
                  </section>

                  <section>
                    <h3 className="text-xs uppercase tracking-wider text-[#A1A1AA] font-semibold mb-1.5">
                      Preventive Recommendations
                    </h3>
                    <ul className="space-y-1.5 text-xs text-[#A1A1AA] list-disc list-inside">
                      {detail.preventive_recommendations.map((rec, i) => (
                        <li key={i}>{rec}</li>
                      ))}
                    </ul>
                  </section>

                  <section>
                    <h3 className="text-xs uppercase tracking-wider text-[#A1A1AA] font-semibold mb-2">
                      Incident Timeline ({detail.timeline.length} events)
                    </h3>
                    <div className="space-y-1.5 max-h-48 overflow-y-auto pr-1">
                      {detail.timeline.map((ev, i) => (
                        <div
                          key={i}
                          className="flex items-center justify-between text-xs p-2 rounded bg-[#111111] border border-[#292929]"
                        >
                          <span className="text-[#F8FAFC]">
                            <strong className="text-[#F43F5E]">{ev.actor}</strong> ·{' '}
                            {ev.action.replace(/\./g, ' ')}
                          </span>
                          <span className="font-mono text-[11px] text-[#71717A]">
                            {formatDate(ev.timestamp)}
                          </span>
                        </div>
                      ))}
                    </div>
                  </section>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
