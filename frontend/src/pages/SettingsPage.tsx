import React, { useState } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { Cpu, KeyRound, Save, ShieldCheck, User as UserIcon } from 'lucide-react';
import { api, getErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';

interface RuntimeSettings {
  app_name: string;
  environment: string;
  llm: {
    provider: string;
    model: string;
    temperature: number;
    external_provider_configured: boolean;
    fallback_mode_active: boolean;
  };
  rag: {
    chroma_mode: string;
    collection_name: string;
    embedding_provider: string;
    embedding_model: string;
  };
  security: {
    redact_sensitive_data: boolean;
    rate_limit_rpm: number;
    access_token_expire_minutes: number;
    refresh_token_expire_days: number;
    max_log_upload_mb: number;
    max_doc_upload_mb: number;
  };
}

export const SettingsPage: React.FC = () => {
  const { user, refreshProfile } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [department, setDepartment] = useState(user?.department || '');
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [statusMsg, setStatusMsg] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  const runtimeQuery = useQuery({
    queryKey: ['runtime-settings'],
    queryFn: async () => (await api.get<RuntimeSettings>('/settings/runtime')).data,
  });

  const profileMutation = useMutation({
    mutationFn: async () =>
      (await api.patch('/auth/me', { full_name: fullName.trim(), department: department.trim() }))
        .data,
    onSuccess: async () => {
      await refreshProfile();
      setStatusMsg({ type: 'ok', text: 'Profile updated successfully.' });
    },
    onError: (err) => setStatusMsg({ type: 'err', text: getErrorMessage(err) }),
  });

  const passwordMutation = useMutation({
    mutationFn: async () =>
      (
        await api.post('/auth/change-password', {
          current_password: currentPassword,
          new_password: newPassword,
        })
      ).data,
    onSuccess: () => {
      setCurrentPassword('');
      setNewPassword('');
      setStatusMsg({ type: 'ok', text: 'Password updated successfully.' });
    },
    onError: (err) => setStatusMsg({ type: 'err', text: getErrorMessage(err) }),
  });

  const rt = runtimeQuery.data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-[#F8FAFC] tracking-tight">
          Account & Platform Settings
        </h1>
        <p className="text-sm text-[#A1A1AA] mt-0.5">
          Manage your profile, credentials, and inspect active AI/RAG and security runtime policies.
        </p>
      </div>

      {statusMsg && (
        <div
          className={`p-3 rounded-lg border text-xs ${
            statusMsg.type === 'ok'
              ? 'bg-[#22C55E]/10 border-[#22C55E]/40 text-[#22C55E]'
              : 'bg-[#EF4444]/10 border-[#EF4444]/40 text-[#EF4444]'
          }`}
        >
          {statusMsg.text}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Profile Form */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            profileMutation.mutate();
          }}
          className="enterprise-card p-5 space-y-4"
        >
          <div className="flex items-center gap-2">
            <UserIcon className="w-4 h-4 text-[#E11D48]" />
            <h2 className="text-sm font-semibold text-[#F8FAFC]">User Profile</h2>
          </div>
          <div>
            <label className="block text-xs text-[#A1A1AA] mb-1">Full Name</label>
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
          <div className="text-xs text-[#A1A1AA] flex items-center justify-between pt-1">
            <span>Email: {user?.email}</span>
            <span className="font-mono text-[#F43F5E]">{user?.role}</span>
          </div>
          <button type="submit" disabled={profileMutation.isPending} className="btn-primary">
            <Save className="w-4 h-4" /> Save Profile
          </button>
        </form>

        {/* Password Form */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            passwordMutation.mutate();
          }}
          className="enterprise-card p-5 space-y-4"
        >
          <div className="flex items-center gap-2">
            <KeyRound className="w-4 h-4 text-[#E11D48]" />
            <h2 className="text-sm font-semibold text-[#F8FAFC]">Change Password</h2>
          </div>
          <div>
            <label className="block text-xs text-[#A1A1AA] mb-1">Current Password</label>
            <input
              type="password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              className="enterprise-input"
              required
            />
          </div>
          <div>
            <label className="block text-xs text-[#A1A1AA] mb-1">New Password (min 8 chars)</label>
            <input
              type="password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="enterprise-input"
              minLength={8}
              required
            />
          </div>
          <button type="submit" disabled={passwordMutation.isPending} className="btn-secondary">
            Update Password
          </button>
        </form>
      </div>

      {/* Runtime Configuration Overview */}
      {rt && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <div className="enterprise-card p-5 space-y-3">
            <div className="flex items-center gap-2">
              <Cpu className="w-4 h-4 text-[#E11D48]" />
              <h2 className="text-sm font-semibold text-[#F8FAFC]">AI & RAG Engine Runtime</h2>
            </div>
            <dl className="grid grid-cols-2 gap-3 text-xs">
              <div className="p-3 rounded-lg bg-[#111111] border border-[#292929]">
                <dt className="text-[#A1A1AA]">LLM Provider</dt>
                <dd className="font-mono text-[#F8FAFC] mt-1">{rt.llm.provider}</dd>
              </div>
              <div className="p-3 rounded-lg bg-[#111111] border border-[#292929]">
                <dt className="text-[#A1A1AA]">External API Status</dt>
                <dd className="font-mono text-[#F43F5E] mt-1">
                  {rt.llm.external_provider_configured ? 'Configured' : 'Deterministic Fallback'}
                </dd>
              </div>
              <div className="p-3 rounded-lg bg-[#111111] border border-[#292929]">
                <dt className="text-[#A1A1AA]">ChromaDB Mode</dt>
                <dd className="font-mono text-[#F8FAFC] mt-1">{rt.rag.chroma_mode}</dd>
              </div>
              <div className="p-3 rounded-lg bg-[#111111] border border-[#292929]">
                <dt className="text-[#A1A1AA]">Embeddings</dt>
                <dd className="font-mono text-[#F8FAFC] mt-1">{rt.rag.embedding_model}</dd>
              </div>
            </dl>
          </div>

          <div className="enterprise-card p-5 space-y-3">
            <div className="flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-[#22C55E]" />
              <h2 className="text-sm font-semibold text-[#F8FAFC]">Security & Guardrails Policy</h2>
            </div>
            <dl className="grid grid-cols-2 gap-3 text-xs">
              <div className="p-3 rounded-lg bg-[#111111] border border-[#292929]">
                <dt className="text-[#A1A1AA]">Secret Redaction</dt>
                <dd className="font-mono text-[#22C55E] mt-1">
                  {rt.security.redact_sensitive_data ? 'Enabled' : 'Disabled'}
                </dd>
              </div>
              <div className="p-3 rounded-lg bg-[#111111] border border-[#292929]">
                <dt className="text-[#A1A1AA]">API Rate Limit</dt>
                <dd className="font-mono text-[#F8FAFC] mt-1">
                  {rt.security.rate_limit_rpm} req/min
                </dd>
              </div>
              <div className="p-3 rounded-lg bg-[#111111] border border-[#292929]">
                <dt className="text-[#A1A1AA]">Access Token TTL</dt>
                <dd className="font-mono text-[#F8FAFC] mt-1">
                  {rt.security.access_token_expire_minutes} min
                </dd>
              </div>
              <div className="p-3 rounded-lg bg-[#111111] border border-[#292929]">
                <dt className="text-[#A1A1AA]">Upload Caps (Log / Doc)</dt>
                <dd className="font-mono text-[#F8FAFC] mt-1">
                  {rt.security.max_log_upload_mb}MB / {rt.security.max_doc_upload_mb}MB
                </dd>
              </div>
            </dl>
          </div>
        </div>
      )}
    </div>
  );
};
