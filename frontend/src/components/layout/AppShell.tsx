import React, { useEffect, useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  Bell,
  Briefcase,
  Cpu,
  Database,
  FileSpreadsheet,
  Globe,
  History,
  LayoutDashboard,
  LogOut,
  Mail,
  Menu,
  MessageSquareWarning,
  Phone,
  QrCode,
  ScanSearch,
  Settings,
  ShieldAlert,
  ShieldCheck,
  ShoppingBag,
  TrendingUp,
  UserCheck,
  Users,
  X,
} from 'lucide-react';
import { useAuth } from '@/context/AuthContext';
import { notificationsApi } from '@/services/api';
import { cn } from '@/lib/utils';

interface NavGroup {
  title: string;
  adminOnly?: boolean;
  items: Array<{ to: string; label: string; icon: React.ReactNode }>;
}

const navGroups: NavGroup[] = [
  {
    title: 'Core Platform',
    items: [
      { to: '/dashboard', label: 'Main Dashboard', icon: <LayoutDashboard className="h-4 w-4" /> },
      { to: '/scanner', label: 'AI Scam Scanner', icon: <ScanSearch className="h-4 w-4" /> },
      { to: '/history', label: 'Scan History', icon: <History className="h-4 w-4" /> },
    ],
  },
  {
    title: 'Threat Scanners',
    items: [
      { to: '/scan/url', label: 'URL Analysis', icon: <Globe className="h-4 w-4" /> },
      { to: '/scan/sms', label: 'SMS Analysis', icon: <MessageSquareWarning className="h-4 w-4" /> },
      { to: '/scan/email', label: 'Email Analysis', icon: <Mail className="h-4 w-4" /> },
      { to: '/scan/job', label: 'Job Scam Detection', icon: <Briefcase className="h-4 w-4" /> },
      { to: '/scan/investment', label: 'Investment Scam', icon: <TrendingUp className="h-4 w-4" /> },
      { to: '/scan/qr', label: 'QR Code Scanner', icon: <QrCode className="h-4 w-4" /> },
      { to: '/scan/phone', label: 'Phone Number', icon: <Phone className="h-4 w-4" /> },
      { to: '/scan/shopping', label: 'Online Shopping', icon: <ShoppingBag className="h-4 w-4" /> },
    ],
  },
  {
    title: 'Intelligence & Alerts',
    items: [
      { to: '/threats', label: 'Threat Intelligence', icon: <ShieldAlert className="h-4 w-4" /> },
      { to: '/reports', label: 'Threat Reports', icon: <AlertTriangle className="h-4 w-4" /> },
      { to: '/notifications', label: 'Notifications', icon: <Bell className="h-4 w-4" /> },
      { to: '/profile', label: 'User Profile', icon: <UserCheck className="h-4 w-4" /> },
    ],
  },
  {
    title: 'Administration & Excel',
    adminOnly: true,
    items: [
      { to: '/admin', label: 'Admin Dashboard', icon: <Activity className="h-4 w-4" /> },
      { to: '/admin/users', label: 'User Management', icon: <Users className="h-4 w-4" /> },
      { to: '/admin/threats', label: 'Threat Management', icon: <Database className="h-4 w-4" /> },
      { to: '/admin/models', label: 'Model Performance', icon: <Cpu className="h-4 w-4" /> },
      { to: '/admin/excel', label: 'Excel DB Management', icon: <FileSpreadsheet className="h-4 w-4" /> },
      { to: '/admin/excel/logs', label: 'Excel Sync Logs', icon: <History className="h-4 w-4" /> },
      { to: '/settings', label: 'Settings', icon: <Settings className="h-4 w-4" /> },
    ],
  },
];

export const AppShell: React.FC<{ title: string; subtitle?: string; children: React.ReactNode }> = ({
  title,
  subtitle,
  children,
}) => {
  const { user, isAdmin, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    let active = true;
    notificationsApi
      .list({ page: 1, page_size: 1, unread_only: true })
      .then((res) => {
        if (active) setUnreadCount(res.total);
      })
      .catch(() => {
        /* ignore background badge error */
      });
    return () => {
      active = false;
    };
  }, [title]);

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const renderSidebarContent = () => (
    <div className="flex h-full flex-col">
      <div className="flex items-center gap-2.5 border-b border-slate-800/80 px-5 py-4">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-blue-600 to-cyan-500 shadow-cyber">
          <ShieldCheck className="h-5 w-5 text-white" />
        </div>
        <div>
          <Link to="/dashboard" className="text-sm font-bold tracking-wide text-white">
            AEGISSCAM AI
          </Link>
          <p className="text-[10px] font-mono uppercase tracking-widest text-cyan-400">
            Threat Defense v1.0
          </p>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-3 py-4 space-y-5">
        {navGroups
          .filter((group) => !group.adminOnly || isAdmin)
          .map((group) => (
            <div key={group.title}>
              <p className="px-3 mb-2 text-[10px] font-semibold uppercase tracking-widest text-slate-500">
                {group.title}
              </p>
              <div className="space-y-1">
                {group.items.map((item) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.to === '/admin' || item.to === '/admin/excel'}
                    onClick={() => setSidebarOpen(false)}
                    className={({ isActive }) =>
                      cn(
                        'flex items-center gap-2.5 rounded-lg px-3 py-2 text-xs font-medium transition-colors',
                        isActive
                          ? 'bg-cyan-500/15 text-cyan-300 border border-cyan-500/30'
                          : 'text-slate-400 hover:bg-slate-800/60 hover:text-slate-100'
                      )
                    }
                  >
                    {item.icon}
                    <span>{item.label}</span>
                  </NavLink>
                ))}
              </div>
            </div>
          ))}
        {!isAdmin && (
          <div>
            <p className="px-3 mb-2 text-[10px] font-semibold uppercase tracking-widest text-slate-500">
              Preferences
            </p>
            <NavLink
              to="/settings"
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                cn(
                  'flex items-center gap-2.5 rounded-lg px-3 py-2 text-xs font-medium transition-colors',
                  isActive
                    ? 'bg-cyan-500/15 text-cyan-300 border border-cyan-500/30'
                    : 'text-slate-400 hover:bg-slate-800/60 hover:text-slate-100'
                )
              }
            >
              <Settings className="h-4 w-4" />
              <span>Settings</span>
            </NavLink>
          </div>
        )}
      </div>

      <div className="border-t border-slate-800/80 p-3">
        <div className="mb-2 rounded-lg bg-navy-950/90 border border-slate-800 p-2.5">
          <p className="text-xs font-semibold text-white truncate">{user?.full_name}</p>
          <p className="text-[11px] text-slate-400 truncate">{user?.email}</p>
          <div className="mt-1.5 flex flex-wrap gap-1">
            {user?.roles.map((r) => (
              <span
                key={r}
                className="rounded bg-blue-500/15 px-1.5 py-0.5 text-[10px] font-mono uppercase text-blue-300 border border-blue-500/30"
              >
                {r}
              </span>
            ))}
          </div>
        </div>
        <button
          type="button"
          onClick={handleLogout}
          className="flex w-full items-center justify-center gap-2 rounded-lg border border-slate-700/80 bg-navy-950 py-2 text-xs font-medium text-slate-300 hover:border-rose-500/40 hover:text-rose-300 transition-colors"
        >
          <LogOut className="h-3.5 w-3.5" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#050B18] text-slate-100">
      <aside className="hidden lg:block w-64 shrink-0 border-r border-slate-800/80 bg-navy-950/95">
        <div className="sticky top-0 h-screen">{renderSidebarContent()}</div>
      </aside>

      {sidebarOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-black/70" onClick={() => setSidebarOpen(false)} />
          <aside className="relative z-10 w-64 bg-navy-950 border-r border-slate-800">
            <button
              type="button"
              onClick={() => setSidebarOpen(false)}
              className="absolute right-3 top-4 text-slate-400 hover:text-white"
            >
              <X className="h-5 w-5" />
            </button>
            {renderSidebarContent()}
          </aside>
        </div>
      )}

      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-slate-800/80 bg-navy-950/85 backdrop-blur-md px-4 lg:px-8 py-3.5">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden rounded-lg border border-slate-800 p-2 text-slate-300 hover:text-white"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="min-w-0">
              <h1 className="text-base lg:text-lg font-bold text-white truncate">{title}</h1>
              {subtitle && <p className="text-xs text-slate-400 truncate">{subtitle}</p>}
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Link
              to="/scanner"
              className="hidden sm:inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-3 py-1.5 text-xs font-medium text-cyan-300 hover:bg-cyan-500/20"
            >
              <ScanSearch className="h-3.5 w-3.5" />
              New Scan
            </Link>
            <Link
              to="/notifications"
              className="relative rounded-lg border border-slate-800 bg-navy-900 p-2 text-slate-300 hover:border-cyan-500/40 hover:text-white"
              aria-label="Notifications"
            >
              <Bell className="h-4 w-4" />
              {unreadCount > 0 && (
                <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-rose-500 px-1 text-[10px] font-bold text-white">
                  {unreadCount > 9 ? '9+' : unreadCount}
                </span>
              )}
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-8 cyber-grid">{children}</main>
      </div>
    </div>
  );
};
