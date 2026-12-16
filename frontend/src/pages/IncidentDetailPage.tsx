import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  ArrowLeft,
  Clock,
  Download,
  FileText,
  Lock,
  Paperclip,
  Save,
  Send,
  Sparkles,
  Upload,
} from 'lucide-react';
import { api, getErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';
import type { IncidentDetail, User } from '../types';
import {
  ErrorState,
  PageSkeleton,
  PriorityBadge,
  SeverityBadge,
  StatusBadge,
  formatDate,
} from '../components/UI';

const STATUSES = ['Open', 'Assigned', 'In Progress', 'Pending', 'Resolved', 'Closed'];
const PRIORITIES = ['Critical', 'High', 'Medium', 'Low'];
const CATEGORIES = [
  'Software',
  'Hardware',
  'Application Errors',
  'Operating System',
  'Account Access',
  'Installation Issues',
  'Other IT Support',
];

export const IncidentDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { isStaff } = useAuth();
  const queryClient = useQueryClient();

  const [statusVal, setStatusVal] = useState('');
  const [priorityVal, setPriorityVal] = useState('');
  const [categoryVal, setCategoryVal] = useState('');
  const [assigneeId, setAssigneeId] = useState('');
  const [resolutionSummary, setResolutionSummary] = useState('');
  const [resolutionSteps, setResolutionSteps] = useState('');

  const [commentBody, setCommentBody] = useState('');
  const [isInternal, setIsInternal] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const detailQuery = useQuery({
    queryKey: ['incident-detail', id],
    queryFn: async () => (await api.get<IncidentDetail>(`/incidents/${id}`)).data,
    enabled: Boolean(id),
  });

  const engineersQuery = useQuery({
    queryKey: ['support-engineers'],
    queryFn: async () => (await api.get<User[]>('/users/engineers')).data,
    enabled: isStaff,
  });

  useEffect(() => {
    if (detailQuery.data) {
      setStatusVal(detailQuery.data.status);
      setPriorityVal(detailQuery.data.priority);
      setCategoryVal(detailQuery.data.category);
      setAssigneeId(detailQuery.data.assignee_id || '');
      setResolutionSummary(detailQuery.data.resolution_summary || '');
      setResolutionSteps(detailQuery.data.resolution_steps || '');
    }
  }, [detailQuery.data]);

  const updateMutation = useMutation({
    mutationFn: async () =>
      (
        await api.patch(`/incidents/${id}`, {
          status: statusVal,
          priority: priorityVal,
          category: categoryVal,
          assignee_id: assigneeId,
          resolution_summary: resolutionSummary,
          resolution_steps: resolutionSteps,
        })
      ).data,
    onSuccess: () => {
      setFeedback('Incident updated successfully.');
      setErrorMsg(null);
      queryClient.invalidateQueries({ queryKey: ['incident-detail', id] });
      queryClient.invalidateQueries({ queryKey: ['incidents'] });
    },
    onError: (err) => setErrorMsg(getErrorMessage(err)),
  });

  const commentMutation = useMutation({
    mutationFn: async () =>
      (
        await api.post(`/incidents/${id}/comments`, {
          body: commentBody.trim(),
          is_internal: isStaff ? isInternal : false,
        })
      ).data,
    onSuccess: () => {
      setCommentBody('');
      setIsInternal(false);
      queryClient.invalidateQueries({ queryKey: ['incident-detail', id] });
    },
    onError: (err) => setErrorMsg(getErrorMessage(err)),
  });

  const uploadMutation = useMutation({
    mutationFn: async (file: File) => {
      const fd = new FormData();
      fd.append('file', file);
      return (await api.post(`/incidents/${id}/attachments`, fd)).data;
    },
    onSuccess: () => {
      setFeedback('Attachment uploaded.');
      setErrorMsg(null);
      queryClient.invalidateQueries({ queryKey: ['incident-detail', id] });
    },
    onError: (err) => setErrorMsg(getErrorMessage(err)),
  });

  const handleDownloadAttachment = async (attId: string, filename: string) => {
    try {
      const res = await api.get(`/incidents/${id}/attachments/${attId}`, {
        responseType: 'blob',
      });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setErrorMsg(getErrorMessage(err, 'Failed to download attachment'));
    }
  };

  if (detailQuery.isLoading) return <PageSkeleton rows={6} />;
  if (detailQuery.isError) {
    return (
      <ErrorState
        message={getErrorMessage(detailQuery.error)}
        onRetry={() => detailQuery.refetch()}
      />
    );
  }

  const inc = detailQuery.data!;

  return (
    <div className="space-y-5">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <Link
            to="/incidents"
            className="inline-flex items-center gap-1.5 text-xs text-[#A1A1AA] hover:text-[#F8FAFC] mb-2"
          >
            <ArrowLeft className="w-3.5 h-3.5" /> Back to Incidents
          </Link>
          <div className="flex flex-wrap items-center gap-2.5">
            <span className="font-mono text-sm font-semibold text-[#F43F5E]">
              {inc.ticket_ref}
            </span>
            <StatusBadge status={inc.status} />
            <PriorityBadge priority={inc.priority} />
            <SeverityBadge severity={inc.severity} />
            {inc.sla_breached && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-[#EF4444]/15 border border-[#EF4444]/40 text-xs text-[#EF4444]">
                <Clock className="w-3 h-3" /> SLA Breached
              </span>
            )}
          </div>
          <h1 className="text-xl font-semibold text-[#F8FAFC] mt-2">{inc.title}</h1>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Link to={`/ai-analysis?incidentId=${inc.id}`} className="btn-primary">
            <Sparkles className="w-4 h-4" /> AI Triage & RCA
          </Link>
          <Link to={`/reports?incidentId=${inc.id}`} className="btn-secondary">
            <FileText className="w-4 h-4 text-[#F43F5E]" /> Generate Report
          </Link>
        </div>
      </div>

      {feedback && (
        <div className="p-3 rounded-lg bg-[#22C55E]/10 border border-[#22C55E]/40 text-xs text-[#22C55E]">
          {feedback}
        </div>
      )}
      {errorMsg && (
        <div className="p-3 rounded-lg bg-[#EF4444]/10 border border-[#EF4444]/40 text-xs text-[#EF4444]">
          {errorMsg}
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        {/* Left: Description, Attachments, Comments */}
        <div className="xl:col-span-8 space-y-5">
          <div className="enterprise-card p-5 space-y-4">
            <h2 className="text-sm font-semibold text-[#F8FAFC]">Incident Description</h2>
            <p className="text-sm text-[#A1A1AA] whitespace-pre-wrap leading-relaxed">
              {inc.description}
            </p>
            {inc.error_message && (
              <div>
                <p className="text-xs font-medium text-[#A1A1AA] mb-1.5">Recorded Error Payload</p>
                <pre className="p-3.5 rounded-lg bg-[#090909] border border-[#292929] font-mono text-xs text-[#F43F5E] overflow-x-auto whitespace-pre-wrap">
                  {inc.error_message}
                </pre>
              </div>
            )}
            <div className="flex flex-wrap gap-4 pt-2 border-t border-[#292929] text-xs text-[#A1A1AA]">
              <span>Reporter: <strong className="text-[#F8FAFC]">{inc.reporter_name}</strong></span>
              <span>System: <strong className="text-[#F8FAFC]">{inc.affected_system || 'N/A'}</strong></span>
              <span>SLA Due: <strong className="text-[#F8FAFC]">{formatDate(inc.sla_due_at)}</strong></span>
            </div>
          </div>

          {/* Attachments */}
          <div className="enterprise-card p-5">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <Paperclip className="w-4 h-4 text-[#E11D48]" />
                <h2 className="text-sm font-semibold text-[#F8FAFC]">
                  Attachments ({inc.attachments.length})
                </h2>
              </div>
              <label className="btn-secondary py-1.5 px-3 text-xs cursor-pointer">
                <Upload className="w-3.5 h-3.5" />
                {uploadMutation.isPending ? 'Uploading...' : 'Upload File'}
                <input
                  type="file"
                  className="hidden"
                  accept=".log,.txt,.csv,.pdf,.png,.jpg,.jpeg,.json"
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    if (f) uploadMutation.mutate(f);
                    e.target.value = '';
                  }}
                />
              </label>
            </div>
            {inc.attachments.length === 0 ? (
              <p className="text-xs text-[#A1A1AA]">No files attached yet.</p>
            ) : (
              <div className="space-y-2">
                {inc.attachments.map((att) => (
                  <div
                    key={att.id}
                    className="flex items-center justify-between p-2.5 rounded-lg bg-[#111111] border border-[#292929]"
                  >
                    <div>
                      <p className="text-xs font-medium text-[#F8FAFC]">{att.filename}</p>
                      <p className="text-[11px] text-[#71717A]">
                        {(att.size_bytes / 1024).toFixed(1)} KB · Uploaded by {att.uploaded_by_name}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleDownloadAttachment(att.id, att.filename)}
                      className="btn-ghost text-xs"
                    >
                      <Download className="w-3.5 h-3.5" /> Download
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Comments & Internal Notes */}
          <div className="enterprise-card p-5 space-y-4">
            <h2 className="text-sm font-semibold text-[#F8FAFC]">
              Comments & Investigation Notes ({inc.comments.length})
            </h2>
            <div className="space-y-3">
              {inc.comments.map((c) => (
                <div
                  key={c.id}
                  className={`p-3.5 rounded-lg border ${
                    c.is_internal
                      ? 'bg-[#F59E0B]/5 border-[#F59E0B]/35'
                      : 'bg-[#111111] border-[#292929]'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2 mb-1.5">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-semibold text-[#F8FAFC]">{c.author_name}</span>
                      <span className="text-[11px] text-[#A1A1AA]">{c.author_role}</span>
                      {c.is_internal && (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-[#F59E0B]/15 text-[#F59E0B] text-[10px] font-medium">
                          <Lock className="w-2.5 h-2.5" /> Internal Note
                        </span>
                      )}
                    </div>
                    <span className="text-[11px] text-[#71717A]">{formatDate(c.created_at)}</span>
                  </div>
                  <p className="text-sm text-[#F8FAFC]/90 whitespace-pre-wrap">{c.body}</p>
                </div>
              ))}
              {inc.comments.length === 0 && (
                <p className="text-xs text-[#A1A1AA]">No comments yet.</p>
              )}
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (commentBody.trim()) commentMutation.mutate();
              }}
              className="pt-3 border-t border-[#292929] space-y-3"
            >
              <textarea
                rows={3}
                value={commentBody}
                onChange={(e) => setCommentBody(e.target.value)}
                placeholder="Add a status update, diagnostic finding, or follow-up question..."
                className="enterprise-input"
              />
              <div className="flex items-center justify-between gap-3">
                {isStaff ? (
                  <label className="inline-flex items-center gap-2 text-xs text-[#A1A1AA] cursor-pointer">
                    <input
                      type="checkbox"
                      checked={isInternal}
                      onChange={(e) => setIsInternal(e.target.checked)}
                      className="rounded border-[#292929] bg-[#111111] accent-[#E11D48]"
                    />
                    Mark as internal IT note (hidden from employees)
                  </label>
                ) : (
                  <span />
                )}
                <button
                  type="submit"
                  disabled={!commentBody.trim() || commentMutation.isPending}
                  className="btn-primary"
                >
                  <Send className="w-3.5 h-3.5" />
                  {commentMutation.isPending ? 'Posting...' : 'Post Comment'}
                </button>
              </div>
            </form>
          </div>
        </div>

        {/* Right: Triage Controls & Activity Timeline */}
        <div className="xl:col-span-4 space-y-5">
          {isStaff && (
            <div className="enterprise-card p-5 space-y-4">
              <h2 className="text-sm font-semibold text-[#F8FAFC]">Triage & Resolution</h2>
              <div className="space-y-3">
                <div>
                  <label className="block text-xs text-[#A1A1AA] mb-1">Status</label>
                  <select
                    value={statusVal}
                    onChange={(e) => setStatusVal(e.target.value)}
                    className="enterprise-input"
                  >
                    {STATUSES.map((s) => (
                      <option key={s} value={s}>
                        {s}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs text-[#A1A1AA] mb-1">Priority</label>
                  <select
                    value={priorityVal}
                    onChange={(e) => setPriorityVal(e.target.value)}
                    className="enterprise-input"
                  >
                    {PRIORITIES.map((p) => (
                      <option key={p} value={p}>
                        {p}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs text-[#A1A1AA] mb-1">Category</label>
                  <select
                    value={categoryVal}
                    onChange={(e) => setCategoryVal(e.target.value)}
                    className="enterprise-input"
                  >
                    {CATEGORIES.map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs text-[#A1A1AA] mb-1">Assigned Engineer</label>
                  <select
                    value={assigneeId}
                    onChange={(e) => setAssigneeId(e.target.value)}
                    className="enterprise-input"
                  >
                    <option value="">Unassigned</option>
                    {(engineersQuery.data || []).map((eng) => (
                      <option key={eng.id} value={eng.id}>
                        {eng.full_name} ({eng.role})
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs text-[#A1A1AA] mb-1">Resolution Summary</label>
                  <textarea
                    rows={2}
                    value={resolutionSummary}
                    onChange={(e) => setResolutionSummary(e.target.value)}
                    placeholder="Document verified resolution once confirmed..."
                    className="enterprise-input"
                  />
                </div>
                <div>
                  <label className="block text-xs text-[#A1A1AA] mb-1">Resolution Steps</label>
                  <textarea
                    rows={2}
                    value={resolutionSteps}
                    onChange={(e) => setResolutionSteps(e.target.value)}
                    placeholder="Concrete steps taken to restore service..."
                    className="enterprise-input"
                  />
                </div>
                <button
                  type="button"
                  onClick={() => updateMutation.mutate()}
                  disabled={updateMutation.isPending}
                  className="btn-primary w-full"
                >
                  <Save className="w-4 h-4" />
                  {updateMutation.isPending ? 'Saving...' : 'Save Ticket Changes'}
                </button>
              </div>
            </div>
          )}

          {/* Activity Timeline */}
          <div className="enterprise-card p-5">
            <h2 className="text-sm font-semibold text-[#F8FAFC] mb-3">Activity Timeline</h2>
            <div className="space-y-3 max-h-96 overflow-y-auto pr-1">
              {inc.activities.map((act) => (
                <div key={act.id} className="border-l-2 border-[#292929] pl-3 py-0.5">
                  <p className="text-xs font-medium text-[#F8FAFC]">
                    {act.action.replace(/\./g, ' ')}
                  </p>
                  <p className="text-[11px] text-[#A1A1AA]">
                    {act.actor_name} · {formatDate(act.created_at)}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
