import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Plus, Shield, Users } from 'lucide-react';
import { api, getErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';
import type { PaginatedResponse, User, UserRole } from '../types';
import { ErrorState, Modal, PageSkeleton, formatDate } from '../components/UI';

const ROLES: UserRole[] = ['Administrator', 'IT Support Engineer', 'Employee'];

interface AuditEntry {
  id: string;
  action: string;
  resource_type: string;
  actor_email: string;
  actor_role: string;
  created_at: string;
}

export const UserManagementPage: React.FC = () => {
  const { isAdmin, user: currentUser } = useAuth();
  const queryClient = useQueryClient();
  const [tab, setTab] = useState<'users' | 'audit'>('users');
  const [createOpen, setCreateOpen] = useState(false);
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState<UserRole>('IT Support Engineer');
  const [department, setDepartment] = useState('IT Operations');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const usersQuery = useQuery({
    queryKey: ['users-list'],
    queryFn: async () =>
      (await api.get<PaginatedResponse<User>>('/users?page=1&page_size=50')).data,
  });

  const auditQuery = useQuery({
    queryKey: ['audit-logs'],
    queryFn: async () =>
      (await api.get<PaginatedResponse<AuditEntry>>('/users/audit-logs?page=1&page_size=40')).data,
    enabled: isAdmin && tab === 'audit',
  });

  const createMutation = useMutation({
    mutationFn: async () =>
      (
        await api.post<User>('/users', {
          full_name: fullName.trim(),
          email: email.trim(),
          password,
          role,
          department: department.trim(),
        })
      ).data,
    onSuccess: () => {
      setCreateOpen(false);
      setFullName('');
      setEmail('');
      setPassword('');
      setErrorMsg(null);
      queryClient.invalidateQueries({ queryKey: ['users-list'] });
    },
    onError: (err) => setErrorMsg(getErrorMessage(err)),
  });

  const updateMutation = useMutation({
    mutationFn: async ({
      userId,
      patch,
    }: {
      userId: string;
      patch: Partial<{ role: UserRole; is_active: boolean }>;
    }) => (await api.patch<User>(`/users/${userId}`, patch)).data,
    onSuccess: () => {
      setErrorMsg(null);
      queryClient.invalidateQueries({ queryKey: ['users-list'] });
    },
    onError: (err) => setErrorMsg(getErrorMessage(err)),
  });

  if (usersQuery.isLoading) return <PageSkeleton rows={5} />;
  if (usersQuery.isError) {
    return (
      <ErrorState
        message={getErrorMessage(usersQuery.error)}
        onRetry={() => usersQuery.refetch()}
      />
    );
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-[#F8FAFC] tracking-tight">
            User Management & RBAC
          </h1>
          <p className="text-sm text-[#A1A1AA] mt-0.5">
            Manage platform accounts, assign backend-enforced roles, and inspect security audit
            logs.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          {isAdmin && (
            <div className="flex items-center p-1 rounded-lg bg-[#181818] border border-[#292929]">
              <button
                type="button"
                onClick={() => setTab('users')}
                className={`px-3 py-1.5 rounded text-xs font-medium ${
                  tab === 'users' ? 'bg-[#E11D48] text-white' : 'text-[#A1A1AA]'
                }`}
              >
                <Users className="w-3.5 h-3.5 inline mr-1" /> Directory
              </button>
              <button
                type="button"
                onClick={() => setTab('audit')}
                className={`px-3 py-1.5 rounded text-xs font-medium ${
                  tab === 'audit' ? 'bg-[#E11D48] text-white' : 'text-[#A1A1AA]'
                }`}
              >
                <Shield className="w-3.5 h-3.5 inline mr-1" /> Audit Logs
              </button>
            </div>
          )}
          {isAdmin && (
            <button type="button" onClick={() => setCreateOpen(true)} className="btn-primary">
              <Plus className="w-4 h-4" /> Add User
            </button>
          )}
        </div>
      </div>

      {errorMsg && (
        <div className="p-3 rounded-lg bg-[#EF4444]/10 border border-[#EF4444]/40 text-xs text-[#EF4444]">
          {errorMsg}
        </div>
      )}

      {tab === 'users' ? (
        <div className="enterprise-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-[#111111] text-xs uppercase text-[#A1A1AA] border-b border-[#292929]">
                <tr>
                  <th className="px-5 py-3 font-medium">User</th>
                  <th className="px-5 py-3 font-medium">Department</th>
                  <th className="px-5 py-3 font-medium">Role</th>
                  <th className="px-5 py-3 font-medium">Status</th>
                  <th className="px-5 py-3 font-medium">Created</th>
                  {isAdmin && <th className="px-5 py-3 font-medium text-right">Actions</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-[#292929]">
                {usersQuery.data!.items.map((u) => (
                  <tr key={u.id} className="hover:bg-[#141414]">
                    <td className="px-5 py-3.5">
                      <p className="font-medium text-[#F8FAFC]">{u.full_name}</p>
                      <p className="text-xs text-[#A1A1AA] font-mono">{u.email}</p>
                    </td>
                    <td className="px-5 py-3.5 text-xs text-[#A1A1AA]">{u.department}</td>
                    <td className="px-5 py-3.5">
                      {isAdmin && u.id !== currentUser?.id ? (
                        <select
                          aria-label={`Change role for ${u.full_name}`}
                          value={u.role}
                          onChange={(e) =>
                            updateMutation.mutate({
                              userId: u.id,
                              patch: { role: e.target.value as UserRole },
                            })
                          }
                          className="enterprise-input py-1.5 text-xs w-44"
                        >
                          {ROLES.map((r) => (
                            <option key={r} value={r}>
                              {r}
                            </option>
                          ))}
                        </select>
                      ) : (
                        <span className="text-xs font-medium text-[#F43F5E]">{u.role}</span>
                      )}
                    </td>
                    <td className="px-5 py-3.5">
                      <span
                        className={`inline-flex px-2 py-0.5 rounded text-xs border ${
                          u.is_active
                            ? 'bg-[#22C55E]/15 text-[#22C55E] border-[#22C55E]/40'
                            : 'bg-zinc-800 text-[#A1A1AA] border-[#292929]'
                        }`}
                      >
                        {u.is_active ? 'Active' : 'Deactivated'}
                      </span>
                    </td>
                    <td className="px-5 py-3.5 text-xs text-[#A1A1AA]">
                      {formatDate(u.created_at)}
                    </td>
                    {isAdmin && (
                      <td className="px-5 py-3.5 text-right">
                        {u.id !== currentUser?.id && (
                          <button
                            type="button"
                            onClick={() =>
                              updateMutation.mutate({
                                userId: u.id,
                                patch: { is_active: !u.is_active },
                              })
                            }
                            className="btn-secondary py-1.5 px-3 text-xs"
                          >
                            {u.is_active ? 'Deactivate' : 'Reactivate'}
                          </button>
                        )}
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <div className="enterprise-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#111111] uppercase text-[#A1A1AA] border-b border-[#292929]">
                <tr>
                  <th className="px-4 py-3 font-medium">Timestamp</th>
                  <th className="px-4 py-3 font-medium">Action</th>
                  <th className="px-4 py-3 font-medium">Resource</th>
                  <th className="px-4 py-3 font-medium">Actor</th>
                  <th className="px-4 py-3 font-medium">Role</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#292929]">
                {(auditQuery.data?.items || []).map((log) => (
                  <tr key={log.id} className="hover:bg-[#141414]">
                    <td className="px-4 py-2.5 font-mono text-[#71717A]">
                      {formatDate(log.created_at)}
                    </td>
                    <td className="px-4 py-2.5 font-mono text-[#F43F5E]">{log.action}</td>
                    <td className="px-4 py-2.5 text-[#A1A1AA]">{log.resource_type}</td>
                    <td className="px-4 py-2.5 text-[#F8FAFC]">{log.actor_email}</td>
                    <td className="px-4 py-2.5 text-[#A1A1AA]">{log.actor_role}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <Modal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="Provision User Account"
        subtitle="Create a new user with explicit RBAC role assignment."
      >
        <form
          onSubmit={(e) => {
            e.preventDefault();
            createMutation.mutate();
          }}
          className="space-y-4"
        >
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-[#A1A1AA] mb-1">Full Name *</label>
              <input
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="enterprise-input"
                required
              />
            </div>
            <div>
              <label className="block text-xs text-[#A1A1AA] mb-1">Department</label>
              <input
                type="text"
                value={department}
                onChange={(e) => setDepartment(e.target.value)}
                className="enterprise-input"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs text-[#A1A1AA] mb-1">Email *</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="enterprise-input"
              required
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-[#A1A1AA] mb-1">Temporary Password *</label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Min 8 characters"
                className="enterprise-input"
                required
              />
            </div>
            <div>
              <label className="block text-xs text-[#A1A1AA] mb-1">Role</label>
              <select
                value={role}
                onChange={(e) => setRole(e.target.value as UserRole)}
                className="enterprise-input"
              >
                {ROLES.map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setCreateOpen(false)} className="btn-secondary">
              Cancel
            </button>
            <button type="submit" disabled={createMutation.isPending} className="btn-primary">
              {createMutation.isPending ? 'Creating...' : 'Create Account'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
