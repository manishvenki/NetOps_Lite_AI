import React from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  Activity,
  AlertOctagon,
  ArrowRight,
  CheckCircle2,
  Clock,
  FileWarning,
  ShieldCheck,
  Sparkles,
  Ticket,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api, getErrorMessage } from '../api/client';
import type { AnalyticsOverview, IncidentSummary, PaginatedResponse } from '../types';
import {
  ErrorState,
  PageSkeleton,
  PriorityBadge,
  StatCard,
  StatusBadge,
  formatDate,
} from '../components/UI';

const PRIORITY_COLORS: Record<string, string> = {
  Critical: '#EF4444',
  High: '#E11D48',
  Medium: '#F59E0B',
  Low: '#71717A',
};

export const DashboardPage: React.FC = () => {
  const analyticsQuery = useQuery({
    queryKey: ['analytics-overview'],
    queryFn: async () => (await api.get<AnalyticsOverview>('/analytics/overview')).data,
  });

  const incidentsQuery = useQuery({
    queryKey: ['recent-incidents'],
    queryFn: async () =>
      (await api.get<PaginatedResponse<IncidentSummary>>('/incidents?page=1&page_size=6')).data,
  });

  if (analyticsQuery.isLoading || incidentsQuery.isLoading) {
    return <PageSkeleton rows={5} />;
  }

  if (analyticsQuery.isError) {
    return (
      <ErrorState
        message={getErrorMessage(analyticsQuery.error)}
        onRetry={() => analyticsQuery.refetch()}
      />
    );
  }

  const stats = analyticsQuery.data!;
  const recent = incidentsQuery.data?.items || [];

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-[#F8FAFC] tracking-tight">
            Operations Overview
          </h1>
          <p className="text-sm text-[#A1A1AA] mt-0.5">
            Real-time IT incident status, SLA compliance, log anomaly signals, and AI insights.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <Link to="/logs" className="btn-secondary">
            <FileWarning className="w-4 h-4 text-[#F43F5E]" />
            Analyze Logs
          </Link>
          <Link to="/incidents" className="btn-primary">
            <Ticket className="w-4 h-4" />
            Manage Incidents
          </Link>
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard
          label="Total Incidents"
          value={stats.total_incidents}
          subtitle={`${stats.open_incidents} active · ${stats.resolved_incidents} resolved`}
          icon={<Ticket className="w-5 h-5" />}
          accent="crimson"
        />
        <StatCard
          label="Critical Incidents"
          value={stats.critical_incidents}
          subtitle={`${stats.sla_breached_count} ticket(s) exceeding SLA`}
          icon={<AlertOctagon className="w-5 h-5" />}
          accent={stats.critical_incidents > 0 ? 'critical' : 'neutral'}
        />
        <StatCard
          label="SLA Compliance"
          value={`${stats.sla_compliance_rate}%`}
          subtitle={
            stats.avg_resolution_hours !== null
              ? `Avg resolution: ${stats.avg_resolution_hours} hrs`
              : 'No resolved tickets yet'
          }
          icon={<ShieldCheck className="w-5 h-5" />}
          accent={stats.sla_compliance_rate >= 90 ? 'success' : 'warning'}
        />
        <StatCard
          label="Log Anomalies Flagged"
          value={stats.total_anomalies_detected}
          subtitle={`${stats.total_log_jobs} log jobs · ${stats.total_knowledge_docs} KB guides`}
          icon={<Activity className="w-5 h-5" />}
          accent={stats.total_anomalies_detected > 0 ? 'warning' : 'neutral'}
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
        <div className="xl:col-span-8 enterprise-card p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-semibold text-[#F8FAFC]">Incident Volume Trends</h2>
              <p className="text-xs text-[#A1A1AA]">Monthly created vs resolved tickets</p>
            </div>
            <Link to="/analytics" className="text-xs text-[#F43F5E] hover:underline flex items-center gap-1">
              Full Analytics <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          <div className="h-64">
            {stats.monthly_trends.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={stats.monthly_trends}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#292929" />
                  <XAxis dataKey="month" stroke="#A1A1AA" fontSize={12} />
                  <YAxis stroke="#A1A1AA" fontSize={12} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#111111',
                      border: '1px solid #292929',
                      borderRadius: '8px',
                      color: '#F8FAFC',
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="created"
                    name="Created"
                    stroke="#E11D48"
                    fill="#E11D48"
                    fillOpacity={0.18}
                    strokeWidth={2}
                  />
                  <Area
                    type="monotone"
                    dataKey="resolved"
                    name="Resolved"
                    stroke="#22C55E"
                    fill="#22C55E"
                    fillOpacity={0.12}
                    strokeWidth={2}
                  />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-sm text-[#A1A1AA]">
                No trend data recorded yet.
              </div>
            )}
          </div>
        </div>

        <div className="xl:col-span-4 enterprise-card p-5">
          <h2 className="text-sm font-semibold text-[#F8FAFC]">Priority Distribution</h2>
          <p className="text-xs text-[#A1A1AA] mb-4">Current incidents by priority level</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={stats.priority_distribution} layout="vertical" margin={{ left: 10 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#292929" horizontal={false} />
                <XAxis type="number" stroke="#A1A1AA" fontSize={12} allowDecimals={false} />
                <YAxis type="category" dataKey="name" stroke="#A1A1AA" fontSize={12} width={65} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#111111',
                    border: '1px solid #292929',
                    borderRadius: '8px',
                    color: '#F8FAFC',
                  }}
                />
                <Bar dataKey="count" name="Incidents" radius={[0, 6, 6, 0]}>
                  {stats.priority_distribution.map((entry) => (
                    <Cell
                      key={entry.name}
                      fill={PRIORITY_COLORS[entry.name] || '#E11D48'}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* AI Insights + Recent Activity + Recent Incidents */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
        {/* Recent Incidents Table */}
        <div className="xl:col-span-8 enterprise-card overflow-hidden">
          <div className="px-5 py-4 border-b border-[#292929] flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-[#F8FAFC]">Recent Incidents</h2>
              <p className="text-xs text-[#A1A1AA]">Latest IT tickets requiring attention</p>
            </div>
            <Link to="/incidents" className="text-xs text-[#F43F5E] hover:underline flex items-center gap-1">
              View All <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-[#111111] text-xs uppercase text-[#A1A1AA] border-b border-[#292929]">
                <tr>
                  <th className="px-5 py-3 font-medium">Ref</th>
                  <th className="px-5 py-3 font-medium">Incident</th>
                  <th className="px-5 py-3 font-medium">Priority</th>
                  <th className="px-5 py-3 font-medium">Status</th>
                  <th className="px-5 py-3 font-medium">SLA</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#292929]">
                {recent.map((inc) => (
                  <tr key={inc.id} className="hover:bg-[#141414] transition-colors">
                    <td className="px-5 py-3 font-mono text-xs text-[#F43F5E] whitespace-nowrap">
                      <Link to={`/incidents/${inc.id}`} className="hover:underline">
                        {inc.ticket_ref}
                      </Link>
                    </td>
                    <td className="px-5 py-3 max-w-xs">
                      <Link
                        to={`/incidents/${inc.id}`}
                        className="font-medium text-[#F8FAFC] hover:text-[#F43F5E] line-clamp-1"
                      >
                        {inc.title}
                      </Link>
                      <p className="text-xs text-[#A1A1AA]">{inc.category}</p>
                    </td>
                    <td className="px-5 py-3 whitespace-nowrap">
                      <PriorityBadge priority={inc.priority} />
                    </td>
                    <td className="px-5 py-3 whitespace-nowrap">
                      <StatusBadge status={inc.status} />
                    </td>
                    <td className="px-5 py-3 whitespace-nowrap text-xs">
                      {inc.sla_breached ? (
                        <span className="inline-flex items-center gap-1 text-[#EF4444] font-medium">
                          <Clock className="w-3.5 h-3.5" /> Breached
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-[#22C55E]">
                          <CheckCircle2 className="w-3.5 h-3.5" /> On Track
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
                {recent.length === 0 && (
                  <tr>
                    <td colSpan={5} className="px-5 py-8 text-center text-sm text-[#A1A1AA]">
                      No incidents found yet. Create your first ticket from the Incidents page.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Right Column: AI Insights + Activity */}
        <div className="xl:col-span-4 space-y-4">
          <div className="enterprise-card p-5">
            <div className="flex items-center gap-2 mb-3">
              <Sparkles className="w-4 h-4 text-[#E11D48]" />
              <h2 className="text-sm font-semibold text-[#F8FAFC]">Operational Insights</h2>
            </div>
            <div className="space-y-2.5">
              {stats.ai_insights.map((ins, i) => (
                <div
                  key={i}
                  className="p-3 rounded-lg bg-[#111111] border border-[#292929]"
                >
                  <p className="text-xs font-semibold text-[#F8FAFC]">{ins.title}</p>
                  <p className="text-xs text-[#A1A1AA] mt-1">{ins.detail}</p>
                </div>
              ))}
            </div>
          </div>

          <div className="enterprise-card p-5">
            <h2 className="text-sm font-semibold text-[#F8FAFC] mb-3">Recent Activity</h2>
            <div className="space-y-3 max-h-60 overflow-y-auto pr-1">
              {stats.recent_activities.slice(0, 6).map((act) => (
                <div key={act.id} className="flex items-start gap-2.5 text-xs">
                  <span className="w-1.5 h-1.5 rounded-full bg-[#E11D48] mt-1.5 shrink-0" />
                  <div className="min-w-0">
                    <p className="text-[#F8FAFC]">
                      <span className="font-medium">{act.actor_name}</span>{' '}
                      <span className="text-[#A1A1AA]">{act.action.replace(/\./g, ' ')}</span>
                    </p>
                    <p className="text-[11px] text-[#71717A]">{formatDate(act.created_at)}</p>
                  </div>
                </div>
              ))}
              {stats.recent_activities.length === 0 && (
                <p className="text-xs text-[#A1A1AA]">No activity recorded yet.</p>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
