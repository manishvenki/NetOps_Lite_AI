import React, { useState } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Activity,
  BarChart3,
  BookOpen,
  Bot,
  ChevronLeft,
  ChevronRight,
  FileSpreadsheet,
  FileText,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  ShieldAlert,
  Sparkles,
  Ticket,
  Users,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

interface NavItem {
  label: string;
  to: string;
  icon: React.ReactNode;
  staffOnly?: boolean;
}

const NAV_ITEMS: NavItem[] = [
  { label: 'Overview', to: '/dashboard', icon: <LayoutDashboard className="w-4 h-4" /> },
  { label: 'Incidents', to: '/incidents', icon: <Ticket className="w-4 h-4" /> },
  { label: 'AI Incident Analysis', to: '/ai-analysis', icon: <Sparkles className="w-4 h-4" /> },
  { label: 'Log Intelligence', to: '/logs', icon: <FileSpreadsheet className="w-4 h-4" /> },
  { label: 'Knowledge Base', to: '/knowledge', icon: <BookOpen className="w-4 h-4" /> },
  { label: 'AI Copilot', to: '/copilot', icon: <Bot className="w-4 h-4" /> },
  { label: 'Analytics', to: '/analytics', icon: <BarChart3 className="w-4 h-4" /> },
  { label: 'Reports', to: '/reports', icon: <FileText className="w-4 h-4" /> },
  { label: 'User Management', to: '/users', icon: <Users className="w-4 h-4" />, staffOnly: true },
  { label: 'Settings', to: '/settings', icon: <Settings className="w-4 h-4" /> },
];

export const Layout: React.FC = () => {
  const { user, isStaff, logout } = useAuth();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();

  const visibleNav = NAV_ITEMS.filter((item) => !item.staffOnly || isStaff);

  const renderNavLinks = (isCollapsed: boolean) => (
    <nav className="flex-1 px-2.5 py-4 space-y-1 overflow-y-auto" aria-label="Primary navigation">
      {visibleNav.map((item) => (
        <NavLink
          key={item.to}
          to={item.to}
          onClick={() => setMobileOpen(false)}
          title={isCollapsed ? item.label : undefined}
          className={({ isActive }) =>
            `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
              isActive
                ? 'bg-[#E11D48]/15 text-[#F8FAFC] border border-[#E11D48]/40'
                : 'text-[#A1A1AA] hover:text-[#F8FAFC] hover:bg-[#181818] border border-transparent'
            }`
          }
        >
          <span className="shrink-0 text-[#F43F5E]">{item.icon}</span>
          {!isCollapsed && <span className="truncate">{item.label}</span>}
        </NavLink>
      ))}
    </nav>
  );

  return (
    <div className="min-h-screen bg-[#090909] text-[#F8FAFC] flex">
      {/* Desktop Sidebar */}
      <aside
        className={`hidden lg:flex flex-col bg-[#111111] border-r border-[#292929] shrink-0 transition-all duration-200 ${
          collapsed ? 'w-[72px]' : 'w-64'
        }`}
      >
        <div className="h-16 px-4 flex items-center justify-between border-b border-[#292929]">
          <div className="flex items-center gap-2.5 overflow-hidden">
            <div className="w-8 h-8 rounded-lg bg-[#E11D48] flex items-center justify-center shrink-0">
              <ShieldAlert className="w-4 h-4 text-white" />
            </div>
            {!collapsed && (
              <div className="leading-tight truncate">
                <span className="font-semibold text-sm tracking-tight text-[#F8FAFC]">
                  NetOps Lite <span className="text-[#E11D48]">AI</span>
                </span>
                <p className="text-[10px] uppercase tracking-widest text-[#A1A1AA]">
                  Incident Intelligence
                </p>
              </div>
            )}
          </div>
          <button
            type="button"
            onClick={() => setCollapsed((c) => !c)}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            className="p-1.5 rounded-md text-[#A1A1AA] hover:text-[#F8FAFC] hover:bg-[#181818]"
          >
            {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
          </button>
        </div>

        {renderNavLinks(collapsed)}

        <div className="p-3 border-t border-[#292929]">
          {!collapsed && user && (
            <div className="px-2.5 py-2 mb-2 rounded-lg bg-[#181818] border border-[#292929]">
              <p className="text-xs font-semibold text-[#F8FAFC] truncate">{user.full_name}</p>
              <p className="text-[11px] text-[#A1A1AA] truncate">{user.role}</p>
            </div>
          )}
          <button
            type="button"
            onClick={logout}
            title="Sign out"
            className="w-full flex items-center justify-center lg:justify-start gap-2.5 px-3 py-2 rounded-lg text-sm text-[#A1A1AA] hover:text-[#F43F5E] hover:bg-[#181818] transition-colors"
          >
            <LogOut className="w-4 h-4 shrink-0" />
            {!collapsed && <span>Sign Out</span>}
          </button>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-black/75"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-10 w-64 bg-[#111111] border-r border-[#292929] flex flex-col">
            <div className="h-16 px-4 flex items-center justify-between border-b border-[#292929]">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-lg bg-[#E11D48] flex items-center justify-center">
                  <ShieldAlert className="w-4 h-4 text-white" />
                </div>
                <span className="font-semibold text-sm text-[#F8FAFC]">
                  NetOps Lite <span className="text-[#E11D48]">AI</span>
                </span>
              </div>
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                aria-label="Close navigation"
                className="p-1.5 text-[#A1A1AA] hover:text-[#F8FAFC]"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            {renderNavLinks(false)}
            <div className="p-3 border-t border-[#292929]">
              <button
                type="button"
                onClick={logout}
                className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm text-[#A1A1AA] hover:text-[#F43F5E]"
              >
                <LogOut className="w-4 h-4" />
                <span>Sign Out</span>
              </button>
            </div>
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 bg-[#111111] border-b border-[#292929] px-4 lg:px-6 flex items-center justify-between sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation menu"
              className="lg:hidden p-2 rounded-lg text-[#A1A1AA] hover:text-[#F8FAFC] hover:bg-[#181818]"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="flex items-center gap-2">
              <Activity className="w-4 h-4 text-[#E11D48]" />
              <span className="text-sm font-medium text-[#F8FAFC]">
                {visibleNav.find((n) => location.pathname.startsWith(n.to))?.label ||
                  'Enterprise IT Operations'}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <span className="hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-[#181818] border border-[#292929] text-xs text-[#A1A1AA]">
              <span className="w-2 h-2 rounded-full bg-[#22C55E]" />
              IT Ops Core
            </span>
            {user && (
              <div className="text-right hidden md:block">
                <p className="text-xs font-medium text-[#F8FAFC]">{user.full_name}</p>
                <p className="text-[11px] text-[#A1A1AA]">{user.department}</p>
              </div>
            )}
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6 max-w-[1600px] w-full mx-auto">
          <motion.div
            key={location.pathname}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.16, ease: 'easeOut' }}
          >
            <Outlet />
          </motion.div>
        </main>
      </div>
    </div>
  );
};
