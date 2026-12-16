import React from 'react';
import { AlertTriangle, Inbox, RefreshCw, X } from 'lucide-react';

export const PriorityBadge: React.FC<{ priority: string }> = ({ priority }) => {
  const map: Record<string, string> = {
    Critical: 'bg-[#EF4444]/15 text-[#EF4444] border-[#EF4444]/40',
    High: 'bg-[#F43F5E]/15 text-[#F43F5E] border-[#F43F5E]/40',
    Medium: 'bg-[#F59E0B]/15 text-[#F59E0B] border-[#F59E0B]/40',
    Low: 'bg-[#A1A1AA]/15 text-[#A1A1AA] border-[#292929]',
  };
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-md text-xs font-medium border ${
        map[priority] || map.Low
      }`}
    >
      {priority}
    </span>
  );
};

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const map: Record<string, string> = {
    Open: 'bg-[#E11D48]/15 text-[#F43F5E] border-[#E11D48]/40',
    Assigned: 'bg-sky-500/15 text-sky-400 border-sky-500/30',
    'In Progress': 'bg-[#F59E0B]/15 text-[#F59E0B] border-[#F59E0B]/40',
    Pending: 'bg-zinc-700/40 text-[#A1A1AA] border-[#292929]',
    Resolved: 'bg-[#22C55E]/15 text-[#22C55E] border-[#22C55E]/40',
    Closed: 'bg-zinc-800 text-[#A1A1AA] border-[#292929]',
  };
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-md text-xs font-medium border ${
        map[status] || map.Pending
      }`}
    >
      {status}
    </span>
  );
};

export const SeverityBadge: React.FC<{ severity: string }> = ({ severity }) => {
  const s = severity.toUpperCase();
  const cls =
    s === 'CRITICAL' || s === 'SEV-1'
      ? 'bg-[#EF4444]/15 text-[#EF4444] border-[#EF4444]/40'
      : s === 'ERROR' || s === 'SEV-2'
      ? 'bg-[#E11D48]/15 text-[#F43F5E] border-[#E11D48]/40'
      : s === 'WARNING' || s === 'SEV-3'
      ? 'bg-[#F59E0B]/15 text-[#F59E0B] border-[#F59E0B]/40'
      : 'bg-zinc-800 text-[#A1A1AA] border-[#292929]';
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-mono border ${cls}`}>
      {severity}
    </span>
  );
};

export const StatCard: React.FC<{
  label: string;
  value: string | number;
  subtitle?: string;
  icon: React.ReactNode;
  accent?: 'crimson' | 'success' | 'warning' | 'critical' | 'neutral';
}> = ({ label, value, subtitle, icon, accent = 'neutral' }) => {
  const accentBorder: Record<string, string> = {
    crimson: 'border-t-2 border-t-[#E11D48]',
    success: 'border-t-2 border-t-[#22C55E]',
    warning: 'border-t-2 border-t-[#F59E0B]',
    critical: 'border-t-2 border-t-[#EF4444]',
    neutral: '',
  };
  return (
    <div className={`enterprise-card p-5 ${accentBorder[accent]}`}>
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-[#A1A1AA]">{label}</p>
          <p className="mt-2 text-2xl font-semibold text-[#F8FAFC] tabular-nums">{value}</p>
          {subtitle && <p className="mt-1 text-xs text-[#A1A1AA]">{subtitle}</p>}
        </div>
        <div className="p-2.5 rounded-lg bg-[#111111] border border-[#292929] text-[#E11D48]">
          {icon}
        </div>
      </div>
    </div>
  );
};

export const PageSkeleton: React.FC<{ rows?: number }> = ({ rows = 4 }) => (
  <div className="space-y-4 animate-pulse" aria-label="Loading content">
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      {[1, 2, 3, 4].map((i) => (
        <div key={i} className="h-28 rounded-xl bg-[#181818] border border-[#292929]" />
      ))}
    </div>
    <div className="rounded-xl bg-[#181818] border border-[#292929] p-5 space-y-3">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="h-10 rounded-lg bg-[#111111]" />
      ))}
    </div>
  </div>
);

export const EmptyState: React.FC<{
  title: string;
  description: string;
  action?: React.ReactNode;
}> = ({ title, description, action }) => (
  <div className="enterprise-card p-10 text-center flex flex-col items-center justify-center">
    <div className="w-12 h-12 rounded-xl bg-[#111111] border border-[#292929] flex items-center justify-center text-[#A1A1AA] mb-4">
      <Inbox className="w-6 h-6" />
    </div>
    <h3 className="text-base font-semibold text-[#F8FAFC]">{title}</h3>
    <p className="mt-1.5 text-sm text-[#A1A1AA] max-w-md">{description}</p>
    {action && <div className="mt-5">{action}</div>}
  </div>
);

export const ErrorState: React.FC<{
  message: string;
  onRetry?: () => void;
}> = ({ message, onRetry }) => (
  <div
    role="alert"
    className="enterprise-card border-[#EF4444]/40 bg-[#181818] p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
  >
    <div className="flex items-start gap-3">
      <AlertTriangle className="w-5 h-5 text-[#EF4444] shrink-0 mt-0.5" />
      <div>
        <h4 className="text-sm font-semibold text-[#F8FAFC]">Unable to load data</h4>
        <p className="text-sm text-[#A1A1AA] mt-0.5">{message}</p>
      </div>
    </div>
    {onRetry && (
      <button type="button" onClick={onRetry} className="btn-secondary shrink-0">
        <RefreshCw className="w-4 h-4" />
        Retry
      </button>
    )}
  </div>
);

export const Modal: React.FC<{
  open: boolean;
  onClose: () => void;
  title: string;
  subtitle?: string;
  children: React.ReactNode;
}> = ({ open, onClose, title, subtitle, children }) => {
  if (!open) return null;
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="modal-title"
    >
      <div className="w-full max-w-2xl max-h-[90vh] overflow-y-auto enterprise-card bg-[#141414] border-[#292929] p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4 pb-4 border-b border-[#292929]">
          <div>
            <h2 id="modal-title" className="text-lg font-semibold text-[#F8FAFC]">
              {title}
            </h2>
            {subtitle && <p className="text-xs text-[#A1A1AA] mt-0.5">{subtitle}</p>}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="p-1.5 rounded-lg text-[#A1A1AA] hover:text-[#F8FAFC] hover:bg-[#222222]"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="mt-5">{children}</div>
      </div>
    </div>
  );
};

export function formatDate(iso?: string | null): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}
