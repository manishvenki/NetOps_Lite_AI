import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  ChevronLeft,
  ChevronRight,
  Clock,
  Filter,
  Plus,
  Search,
  Sparkles,
} from 'lucide-react';
import { api, getErrorMessage } from '../api/client';
import type { IncidentSummary, PaginatedResponse } from '../types';
import {
  EmptyState,
  ErrorState,
  Modal,
  PageSkeleton,
  PriorityBadge,
  SeverityBadge,
  StatusBadge,
  formatDate,
} from '../components/UI';

const CATEGORIES = [
  'Software',
  'Hardware',
  'Application Errors',
  'Operating System',
  'Account Access',
  'Installation Issues',
  'Other IT Support',
];
const PRIORITIES = ['Critical', 'High', 'Medium', 'Low'];
const STATUSES = ['Open', 'Assigned', 'In Progress', 'Pending', 'Resolved', 'Closed'];

export const IncidentsPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [priorityFilter, setPriorityFilter] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [slaOnly, setSlaOnly] = useState(false);
  const [page, setPage] = useState(1);

  const [createOpen, setCreateOpen] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [category, setCategory] = useState('Application Errors');
  const [subcategory, setSubcategory] = useState('');
  const [priority, setPriority] = useState('Medium');
  const [severity, setSeverity] = useState('Sev-3');
  const [affectedSystem, setAffectedSystem] = useState('');
  const [errorMessage, setErrorMessage] = useState('');
  const [tags, setTags] = useState('');

  const incidentsQuery = useQuery({
    queryKey: ['incidents', search, statusFilter, priorityFilter, categoryFilter, slaOnly, page],
    queryFn: async () => {
      const params = new URLSearchParams({ page: String(page), page_size: '12' });
      if (search.trim()) params.set('search', search.trim());
      if (statusFilter) params.set('status', statusFilter);
      if (priorityFilter) params.set('priority', priorityFilter);
      if (categoryFilter) params.set('category', categoryFilter);
      if (slaOnly) params.set('sla_breached', 'true');
      return (await api.get<PaginatedResponse<IncidentSummary>>(`/incidents?${params}`)).data;
    },
  });

  const createMutation = useMutation({
    mutationFn: async () => {
      const payload = {
        title: title.trim(),
        description: description.trim(),
        category,
        subcategory: subcategory.trim(),
        priority,
        severity,
        affected_system: affectedSystem.trim(),
        error_message: errorMessage.trim(),
        tags: tags
          .split(',')
          .map((t) => t.trim())
          .filter(Boolean),
      };
      return (await api.post<IncidentSummary>('/incidents', payload)).data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['incidents'] });
      queryClient.invalidateQueries({ queryKey: ['analytics-overview'] });
      setCreateOpen(false);
      setTitle('');
      setDescription('');
      setSubcategory('');
      setAffectedSystem('');
      setErrorMessage('');
      setTags('');
      setFormError(null);
    },
    onError: (err) => setFormError(getErrorMessage(err)),
  });

  const handleCreateSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (title.trim().length < 4 || description.trim().length < 10) {
      setFormError('Title (min 4 chars) and detailed description (min 10 chars) are required.');
      return;
    }
    setFormError(null);
    createMutation.mutate();
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-[#F8FAFC] tracking-tight">
            Incident Management
          </h1>
          <p className="text-sm text-[#A1A1AA] mt-0.5">
            Track, triage, assign, and resolve enterprise IT support incidents.
          </p>
        </div>
        <button type="button" onClick={() => setCreateOpen(true)} className="btn-primary">
          <Plus className="w-4 h-4" />
          New Incident
        </button>
      </div>

      {/* Filters Toolbar */}
      <div className="enterprise-card p-4 grid grid-cols-1 md:grid-cols-12 gap-3 items-center">
        <div className="md:col-span-4 relative">
          <Search className="w-4 h-4 text-[#71717A] absolute left-3 top-3" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            placeholder="Search ticket ref, title, error, system..."
            className="enterprise-input pl-9"
          />
        </div>
        <div className="md:col-span-2">
          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
            className="enterprise-input"
          >
            <option value="">All Statuses</option>
            {STATUSES.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </div>
        <div className="md:col-span-2">
          <select
            aria-label="Filter by priority"
            value={priorityFilter}
            onChange={(e) => {
              setPriorityFilter(e.target.value);
              setPage(1);
            }}
            className="enterprise-input"
          >
            <option value="">All Priorities</option>
            {PRIORITIES.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>
        </div>
        <div className="md:col-span-2">
          <select
            aria-label="Filter by category"
            value={categoryFilter}
            onChange={(e) => {
              setCategoryFilter(e.target.value);
              setPage(1);
            }}
            className="enterprise-input"
          >
            <option value="">All Categories</option>
            {CATEGORIES.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>
        <div className="md:col-span-2 flex items-center justify-end">
          <button
            type="button"
            onClick={() => {
              setSlaOnly((v) => !v);
              setPage(1);
            }}
            className={`w-full inline-flex items-center justify-center gap-1.5 px-3 py-2.5 rounded-lg text-xs font-medium border transition-colors ${
              slaOnly
                ? 'bg-[#EF4444]/15 border-[#EF4444]/50 text-[#EF4444]'
                : 'bg-[#111111] border-[#292929] text-[#A1A1AA] hover:text-[#F8FAFC]'
            }`}
          >
            <Filter className="w-3.5 h-3.5" />
            SLA Breached
          </button>
        </div>
      </div>

      {/* Table */}
      {incidentsQuery.isLoading ? (
        <PageSkeleton rows={6} />
      ) : incidentsQuery.isError ? (
        <ErrorState
          message={getErrorMessage(incidentsQuery.error)}
          onRetry={() => incidentsQuery.refetch()}
        />
      ) : incidentsQuery.data && incidentsQuery.data.items.length === 0 ? (
        <EmptyState
          title="No matching incidents"
          description="Adjust your filters or create a new IT incident ticket to get started."
          action={
            <button type="button" onClick={() => setCreateOpen(true)} className="btn-primary">
              <Plus className="w-4 h-4" /> Create Incident
            </button>
          }
        />
      ) : (
        <div className="enterprise-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-[#111111] text-xs uppercase text-[#A1A1AA] border-b border-[#292929]">
                <tr>
                  <th className="px-4 py-3 font-medium">Ticket</th>
                  <th className="px-4 py-3 font-medium">Title & System</th>
                  <th className="px-4 py-3 font-medium">Category</th>
                  <th className="px-4 py-3 font-medium">Priority / Sev</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 font-medium">Assignee</th>
                  <th className="px-4 py-3 font-medium">Created</th>
                  <th className="px-4 py-3 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#292929]">
                {incidentsQuery.data!.items.map((inc) => (
                  <tr key={inc.id} className="hover:bg-[#141414] transition-colors">
                    <td className="px-4 py-3.5 whitespace-nowrap">
                      <Link
                        to={`/incidents/${inc.id}`}
                        className="font-mono text-xs font-medium text-[#F43F5E] hover:underline"
                      >
                        {inc.ticket_ref}
                      </Link>
                      {inc.sla_breached && (
                        <div className="flex items-center gap-1 text-[10px] text-[#EF4444] mt-0.5">
                          <Clock className="w-3 h-3" /> SLA Breached
                        </div>
                      )}
                    </td>
                    <td className="px-4 py-3.5 max-w-sm">
                      <Link
                        to={`/incidents/${inc.id}`}
                        className="font-medium text-[#F8FAFC] hover:text-[#F43F5E] line-clamp-1"
                      >
                        {inc.title}
                      </Link>
                      <p className="text-xs text-[#A1A1AA] truncate">
                        {inc.affected_system || inc.reporter_name}
                      </p>
                    </td>
                    <td className="px-4 py-3.5 text-xs text-[#A1A1AA] whitespace-nowrap">
                      {inc.category}
                    </td>
                    <td className="px-4 py-3.5 whitespace-nowrap">
                      <div className="flex items-center gap-1.5">
                        <PriorityBadge priority={inc.priority} />
                        <SeverityBadge severity={inc.severity} />
                      </div>
                    </td>
                    <td className="px-4 py-3.5 whitespace-nowrap">
                      <StatusBadge status={inc.status} />
                    </td>
                    <td className="px-4 py-3.5 text-xs text-[#A1A1AA] whitespace-nowrap">
                      {inc.assignee_name || <span className="text-[#71717A]">Unassigned</span>}
                    </td>
                    <td className="px-4 py-3.5 text-xs text-[#A1A1AA] whitespace-nowrap">
                      {formatDate(inc.created_at)}
                    </td>
                    <td className="px-4 py-3.5 text-right whitespace-nowrap">
                      <Link
                        to={`/ai-analysis?incidentId=${inc.id}`}
                        className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-md bg-[#111111] hover:bg-[#E11D48]/15 border border-[#292929] hover:border-[#E11D48]/50 text-xs text-[#F8FAFC] transition-colors"
                      >
                        <Sparkles className="w-3.5 h-3.5 text-[#E11D48]" />
                        AI Triage
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          <div className="px-4 py-3 bg-[#111111] border-t border-[#292929] flex items-center justify-between text-xs text-[#A1A1AA]">
            <span>
              Showing page {incidentsQuery.data!.page} of {incidentsQuery.data!.total_pages} (
              {incidentsQuery.data!.total} total incidents)
            </span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="btn-secondary py-1.5 px-2.5 text-xs"
              >
                <ChevronLeft className="w-3.5 h-3.5" /> Prev
              </button>
              <button
                type="button"
                disabled={page >= incidentsQuery.data!.total_pages}
                onClick={() => setPage((p) => p + 1)}
                className="btn-secondary py-1.5 px-2.5 text-xs"
              >
                Next <ChevronRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Create Incident Modal */}
      <Modal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="Create IT Incident Ticket"
        subtitle="Log an application error, workstation issue, access failure, or software incident."
      >
        <form onSubmit={handleCreateSubmit} className="space-y-4" noValidate>
          {formError && (
            <div className="p-3 rounded-lg bg-[#EF4444]/10 border border-[#EF4444]/40 text-xs text-[#EF4444]">
              {formError}
            </div>
          )}
          <div>
            <label htmlFor="inc-title" className="block text-xs font-medium text-[#A1A1AA] mb-1">
              Incident Title *
            </label>
            <input
              id="inc-title"
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., ERP Invoice API returning HTTP 503 during monthly batch"
              className="enterprise-input"
              required
            />
          </div>
          <div>
            <label htmlFor="inc-desc" className="block text-xs font-medium text-[#A1A1AA] mb-1">
              Detailed Description *
            </label>
            <textarea
              id="inc-desc"
              rows={4}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Describe impact, reproduction steps, affected users, and start time..."
              className="enterprise-input"
              required
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-[#A1A1AA] mb-1">Category</label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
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
              <label className="block text-xs font-medium text-[#A1A1AA] mb-1">Subcategory</label>
              <input
                type="text"
                value={subcategory}
                onChange={(e) => setSubcategory(e.target.value)}
                placeholder="e.g., Connection Pool, SSO, Driver"
                className="enterprise-input"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-[#A1A1AA] mb-1">Priority</label>
              <select
                value={priority}
                onChange={(e) => setPriority(e.target.value)}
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
              <label className="block text-xs font-medium text-[#A1A1AA] mb-1">Severity</label>
              <select
                value={severity}
                onChange={(e) => setSeverity(e.target.value)}
                className="enterprise-input"
              >
                {['Sev-1', 'Sev-2', 'Sev-3', 'Sev-4'].map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-[#A1A1AA] mb-1">
                Affected Application / System
              </label>
              <input
                type="text"
                value={affectedSystem}
                onChange={(e) => setAffectedSystem(e.target.value)}
                placeholder="e.g., ERP Billing API"
                className="enterprise-input"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-[#A1A1AA] mb-1">
                Tags (comma-separated)
              </label>
              <input
                type="text"
                value={tags}
                onChange={(e) => setTags(e.target.value)}
                placeholder="erp, http-503, timeout"
                className="enterprise-input"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium text-[#A1A1AA] mb-1">
              Error Message / Stack Snippet (optional)
            </label>
            <textarea
              rows={2}
              value={errorMessage}
              onChange={(e) => setErrorMessage(e.target.value)}
              placeholder="Paste exact error output..."
              className="enterprise-input font-mono text-xs"
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setCreateOpen(false)} className="btn-secondary">
              Cancel
            </button>
            <button type="submit" disabled={createMutation.isPending} className="btn-primary">
              {createMutation.isPending ? 'Creating...' : 'Create Ticket'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
