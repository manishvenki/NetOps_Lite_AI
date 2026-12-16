import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertCircle, ArrowRight, Lock, Mail, ShieldAlert, User as UserIcon, Building2 } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { getErrorMessage } from '../api/client';

export const LoginRegisterPage: React.FC = () => {
  const { login, register } = useAuth();
  const navigate = useNavigate();

  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [department, setDepartment] = useState('IT Operations');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!email.trim() || !password) {
      setError('Email and password are required.');
      return;
    }
    if (mode === 'register') {
      if (fullName.trim().length < 2) {
        setError('Please enter your full name.');
        return;
      }
      if (password.length < 8) {
        setError('Password must be at least 8 characters long.');
        return;
      }
    }

    setSubmitting(true);
    try {
      if (mode === 'login') {
        await login(email.trim(), password);
      } else {
        await register(fullName.trim(), email.trim(), password, department.trim() || 'Engineering');
      }
      navigate('/dashboard', { replace: true });
    } catch (err) {
      setError(getErrorMessage(err, 'Authentication failed. Please verify your credentials.'));
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = (demoEmail: string, demoPass: string) => {
    setMode('login');
    setEmail(demoEmail);
    setPassword(demoPass);
    setError(null);
  };

  return (
    <div className="min-h-screen bg-[#090909] flex items-center justify-center p-4">
      <div className="w-full max-w-5xl grid grid-cols-1 lg:grid-cols-12 enterprise-card overflow-hidden bg-[#111111]">
        {/* Left Brand Panel */}
        <div className="lg:col-span-5 bg-[#141414] border-b lg:border-b-0 lg:border-r border-[#292929] p-8 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-[#E11D48] flex items-center justify-center">
                <ShieldAlert className="w-5 h-5 text-white" />
              </div>
              <div>
                <h1 className="text-lg font-bold tracking-tight text-[#F8FAFC]">
                  NetOps Lite <span className="text-[#E11D48]">AI</span>
                </h1>
                <p className="text-xs text-[#A1A1AA]">IT Operations & Incident Intelligence</p>
              </div>
            </div>

            <h2 className="mt-8 text-2xl font-semibold text-[#F8FAFC] leading-snug">
              Evidence-first incident intelligence for modern IT operations teams.
            </h2>
            <p className="mt-3 text-sm text-[#A1A1AA] leading-relaxed">
              Manage incident lifecycles, parse application logs with Isolation Forest anomaly
              detection, query RBAC-enforced troubleshooting knowledge, and generate auditable
              post-incident PDF reports.
            </p>

            <div className="mt-8 space-y-3">
              {[
                'Human-reviewed AI triage & duplicate similarity detection',
                'Deterministic log parsing with automatic secret redaction',
                'Grounded RAG knowledge base with verifiable citations',
                'Strict backend role-based access control & audit trail',
              ].map((item) => (
                <div key={item} className="flex items-start gap-2.5 text-xs text-[#A1A1AA]">
                  <span className="w-1.5 h-1.5 rounded-full bg-[#E11D48] mt-1.5 shrink-0" />
                  <span>{item}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="mt-8 pt-6 border-t border-[#292929]">
            <p className="text-[11px] uppercase tracking-wider text-[#A1A1AA] mb-2.5">
              Seeded Local Demo Accounts
            </p>
            <div className="grid grid-cols-1 gap-2">
              <button
                type="button"
                onClick={() => fillDemo('admin@netopslite.ai', 'AdminPassword123!')}
                className="text-left px-3 py-2 rounded-lg bg-[#181818] hover:bg-[#202020] border border-[#292929] transition-colors"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-[#F8FAFC]">Administrator</span>
                  <span className="text-[10px] text-[#F43F5E] font-mono">admin@netopslite.ai</span>
                </div>
              </button>
              <button
                type="button"
                onClick={() => fillDemo('marcus.support@netopslite.ai', 'SupportPassword123!')}
                className="text-left px-3 py-2 rounded-lg bg-[#181818] hover:bg-[#202020] border border-[#292929] transition-colors"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-[#F8FAFC]">IT Support Engineer</span>
                  <span className="text-[10px] text-[#A1A1AA] font-mono">marcus.support@netopslite.ai</span>
                </div>
              </button>
              <button
                type="button"
                onClick={() => fillDemo('employee@netopslite.ai', 'EmployeePassword123!')}
                className="text-left px-3 py-2 rounded-lg bg-[#181818] hover:bg-[#202020] border border-[#292929] transition-colors"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-[#F8FAFC]">Employee</span>
                  <span className="text-[10px] text-[#A1A1AA] font-mono">employee@netopslite.ai</span>
                </div>
              </button>
            </div>
          </div>
        </div>

        {/* Right Form Panel */}
        <div className="lg:col-span-7 p-8 lg:p-10 flex flex-col justify-center">
          <div className="flex items-center gap-2 p-1 rounded-lg bg-[#181818] border border-[#292929] w-fit mb-6">
            <button
              type="button"
              onClick={() => {
                setMode('login');
                setError(null);
              }}
              className={`px-4 py-1.5 rounded-md text-xs font-medium transition-colors ${
                mode === 'login' ? 'bg-[#E11D48] text-white' : 'text-[#A1A1AA] hover:text-[#F8FAFC]'
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setMode('register');
                setError(null);
              }}
              className={`px-4 py-1.5 rounded-md text-xs font-medium transition-colors ${
                mode === 'register'
                  ? 'bg-[#E11D48] text-white'
                  : 'text-[#A1A1AA] hover:text-[#F8FAFC]'
              }`}
            >
              Create Account
            </button>
          </div>

          <h3 className="text-xl font-semibold text-[#F8FAFC]">
            {mode === 'login' ? 'Sign in to your workspace' : 'Register an operational account'}
          </h3>
          <p className="text-sm text-[#A1A1AA] mt-1">
            {mode === 'login'
              ? 'Enter your corporate credentials to access incident intelligence.'
              : 'New self-registered accounts start with Employee permissions.'}
          </p>

          {error && (
            <div
              role="alert"
              className="mt-5 p-3.5 rounded-lg bg-[#EF4444]/10 border border-[#EF4444]/40 flex items-start gap-2.5 text-sm text-[#EF4444]"
            >
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4" noValidate>
            {mode === 'register' && (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label htmlFor="full-name" className="block text-xs font-medium text-[#A1A1AA] mb-1.5">
                    Full Name
                  </label>
                  <div className="relative">
                    <UserIcon className="w-4 h-4 text-[#71717A] absolute left-3 top-3" />
                    <input
                      id="full-name"
                      type="text"
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      placeholder="Alex Morgan"
                      className="enterprise-input pl-9"
                      required
                    />
                  </div>
                </div>
                <div>
                  <label htmlFor="department" className="block text-xs font-medium text-[#A1A1AA] mb-1.5">
                    Department
                  </label>
                  <div className="relative">
                    <Building2 className="w-4 h-4 text-[#71717A] absolute left-3 top-3" />
                    <input
                      id="department"
                      type="text"
                      value={department}
                      onChange={(e) => setDepartment(e.target.value)}
                      placeholder="Engineering"
                      className="enterprise-input pl-9"
                    />
                  </div>
                </div>
              </div>
            )}

            <div>
              <label htmlFor="email" className="block text-xs font-medium text-[#A1A1AA] mb-1.5">
                Work Email
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-[#71717A] absolute left-3 top-3" />
                <input
                  id="email"
                  type="email"
                  autoComplete="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@company.com"
                  className="enterprise-input pl-9"
                  required
                />
              </div>
            </div>

            <div>
              <label htmlFor="password" className="block text-xs font-medium text-[#A1A1AA] mb-1.5">
                Password
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-[#71717A] absolute left-3 top-3" />
                <input
                  id="password"
                  type="password"
                  autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder={mode === 'login' ? '••••••••••••' : 'Minimum 8 characters'}
                  className="enterprise-input pl-9"
                  required
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="btn-primary w-full mt-2 py-3"
            >
              <span>
                {submitting
                  ? 'Authenticating...'
                  : mode === 'login'
                  ? 'Sign In to NetOps Lite AI'
                  : 'Create Account'}
              </span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};
