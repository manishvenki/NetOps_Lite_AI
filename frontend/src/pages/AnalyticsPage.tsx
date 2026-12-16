import React from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  AlertOctagon,
  CheckCircle2,
  Clock,
  Layers,
  ShieldCheck,
  Users,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api, getErrorMessage } from '../api/client';
import type { AnalyticsOverview } from '../types';
import { ErrorState, PageSkeleton, StatCard } from '../components/UI';

const CAT_COLORS = ['#E11D48', '#F43F5E', '#F59E0B', '#22C55E', '#38BDF8', '#A855F7', '#71717A'];

export const AnalyticsPage: React.FC = () => {
  const query = useQuery({
    queryKey: ['analytics-overview'],
    queryFn: async () => (await api.get<AnalyticsOverview>('/analytics/overview')).data,
  });

  if (query.isLoading) return <PageSkeleton rows={6} />;
  if (query.isError) {
    return <ErrorState message={getErrorMessage(query.error)} onRetry={() => query.refetch()} />;
  }

  const data = query.data!;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-[#F8FAFC] tracking-tight">
          Operational Incident Analytics
        </h1>
        <p className="text-sm text-[#A1A1AA] mt-0.5">
          Live MongoDB aggregations across incident volume, SLA compliance, resolution speed,
          recurring drivers, and support engineer workload.
        </p>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
        <StatCard
          label="Total Incidents"
          value={data.total_incidents}
          icon={<Layers className="w-5 h-5" />}
          accent="crimson"
        />
        <StatCard
          label="Open Backlog"
          value={data.open_incidents}
          icon={<Clock className="w-5 h-5" />}
          accent="warning"
        />
        <StatCard
          label="Resolved"
          value={data.resolved_incidents}
          icon={<CheckCircle2 className="w-5 h-5" />}
          accent="success"
        />
        <StatCard
          label="Critical"
          value={data.critical_incidents}
          icon={<AlertOctagon className="w-5 h-5" />}
          accent="critical"
        />
        <StatCard
          label="SLA Compliance"
          value={`${data.sla_compliance_rate}%`}
          subtitle={
            data.avg_resolution_hours !== null
              ? `MTTR: ${data.avg_resolution_hours}h`
              : 'MTTR: N/A'
          }
          icon={<ShieldCheck className="w-5 h-5" />}
          accent={data.sla_compliance_rate >= 90 ? 'success' : 'warning'}
        />
      </div>

      {/* Monthly Trend + Category Distribution */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <div className="xl:col-span-7 enterprise-card p-5">
          <h2 className="text-sm font-semibold text-[#F8FAFC]">Monthly Incident Trends</h2>
          <p className="text-xs text-[#A1A1AA] mb-4">Created, Resolved, and Critical counts</p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.monthly_trends}>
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
                <Legend />
                <Line type="monotone" dataKey="created" stroke="#E11D48" strokeWidth={2.5} name="Created" />
                <Line type="monotone" dataKey="resolved" stroke="#22C55E" strokeWidth={2.5} name="Resolved" />
                <Line type="monotone" dataKey="critical" stroke="#F59E0B" strokeWidth={2} name="Critical" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="xl:col-span-5 enterprise-card p-5">
          <h2 className="text-sm font-semibold text-[#F8FAFC]">Category Distribution</h2>
          <p className="text-xs text-[#A1A1AA] mb-4">Volume across IT support domains</p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.category_distribution} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#292929" horizontal={false} />
                <XAxis type="number" stroke="#A1A1AA" fontSize={12} allowDecimals={false} />
                <YAxis type="category" dataKey="name" stroke="#A1A1AA" fontSize={11} width={125} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#111111',
                    border: '1px solid #292929',
                    borderRadius: '8px',
                    color: '#F8FAFC',
                  }}
                />
                <Bar dataKey="count" name="Incidents" radius={[0, 6, 6, 0]}>
                  {data.category_distribution.map((entry, idx) => (
                    <Cell key={entry.name} fill={CAT_COLORS[idx % CAT_COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Engineer Workload + Recurring Incidents */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <div className="xl:col-span-6 enterprise-card p-5">
          <div className="flex items-center gap-2 mb-4">
            <Users className="w-4 h-4 text-[#E11D48]" />
            <h2 className="text-sm font-semibold text-[#F8FAFC]">Support Engineer Workload</h2>
          </div>
          {data.engineer_workload.length === 0 ? (
            <p className="text-xs text-[#A1A1AA] py-8 text-center">
              No assigned engineers recorded yet.
            </p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.engineer_workload}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#292929" />
                  <XAxis dataKey="engineer_name" stroke="#A1A1AA" fontSize={12} />
                  <YAxis stroke="#A1A1AA" fontSize={12} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#111111',
                      border: '1px solid #292929',
                      borderRadius: '8px',
                      color: '#F8FAFC',
                    }}
                  />
                  <Legend />
                  <Bar dataKey="open_count" stackId="w" name="Open/Assigned" fill="#E11D48" />
                  <Bar dataKey="in_progress_count" stackId="w" name="In Progress" fill="#F59E0B" />
                  <Bar dataKey="resolved_count" stackId="w" name="Resolved" fill="#22C55E" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="xl:col-span-6 enterprise-card overflow-hidden">
          <div className="px-5 py-4 border-b border-[#292929]">
            <h2 className="text-sm font-semibold text-[#F8FAFC]">Recurring Incident Analysis</h2>
            <p className="text-xs text-[#A1A1AA]">Top category & affected system hotspots</p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-[#111111] text-xs uppercase text-[#A1A1AA] border-b border-[#292929]">
                <tr>
                  <th className="px-5 py-3 font-medium">Category</th>
                  <th className="px-5 py-3 font-medium">Affected System</th>
                  <th className="px-5 py-3 font-medium">Latest Ticket</th>
                  <th className="px-5 py-3 font-medium text-right">Count</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#292929]">
                {data.recurring_incidents.map((rec, i) => (
                  <tr key={i} className="hover:bg-[#141414]">
                    <td className="px-5 py-3 text-xs text-[#F8FAFC]">{rec.category}</td>
                    <td className="px-5 py-3 text-xs text-[#A1A1AA]">{rec.affected_system}</td>
                    <td className="px-5 py-3 font-mono text-xs text-[#F43F5E]">
                      {rec.latest_ticket_ref}
                    </td>
                    <td className="px-5 py-3 text-right font-semibold text-xs text-[#F8FAFC]">
                      {rec.count}
                    </td>
                  </tr>
                ))}
                {data.recurring_incidents.length === 0 && (
                  <tr>
                    <td colSpan={4} className="px-5 py-8 text-center text-xs text-[#A1A1AA]">
                      No recurring patterns detected yet.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};
