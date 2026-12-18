import React, { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  Award,
  BarChart3,
  BookOpen,
  Briefcase,
  Code2,
  Compass,
  FolderGit2,
  LayoutDashboard,
  LogOut,
  Map,
  Menu,
  MessageSquare,
  MessageSquareText,
  Mic,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  UserCheck,
  Users,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const STUDENT_NAV = [
  { to: '/dashboard', label: 'Student Dashboard', icon: LayoutDashboard },
  { to: '/discovery', label: 'AI Skill Discovery', icon: MessageSquareText },
  { to: '/skills', label: 'My Skills', icon: Award },
  { to: '/assessment', label: 'Skill Assessment', icon: UserCheck },
  { to: '/career-roles', label: 'Career Recommendations', icon: Compass },
  { to: '/roadmap', label: 'Learning Roadmap', icon: Map },
  { to: '/projects', label: 'Projects', icon: FolderGit2 },
  { to: '/progress', label: 'Progress', icon: TrendingUp },
  { to: '/opportunities', label: 'Opportunities', icon: Briefcase },
];

const ADMIN_NAV = [
  { to: '/admin/dashboard', label: 'Admin Dashboard', icon: ShieldCheck },
  { to: '/admin/students', label: 'Student Management', icon: Users },
  { to: '/admin/skills', label: 'Skill Management', icon: Award },
  { to: '/admin/coding-questions', label: 'Coding Question Management', icon: Code2 },
  { to: '/admin/communication-questions', label: 'Communication Question Management', icon: MessageSquare },
  { to: '/admin/voice-questions', label: 'Voice Assessment Management', icon: Mic },
  { to: '/admin/analytics', label: 'Assessment Analytics', icon: BarChart3 },
  { to: '/admin/roles', label: 'Job Role Management', icon: Compass },
  { to: '/admin/resources', label: 'Learning Resource Management', icon: BookOpen },
  { to: '/admin/projects', label: 'Project Management', icon: FolderGit2 },
  { to: '/admin/opportunities', label: 'Job & Internship Management', icon: Briefcase },
];

export default function Layout({ title, subtitle, children }) {
  const { user, isAdmin, logout, systemStatus } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const navItems = isAdmin ? ADMIN_NAV : STUDENT_NAV;
  const isDemoDb = systemStatus?.database_mode !== 'supabase';
  const isDemoAi = systemStatus?.ai_mode !== 'live';

  const SidebarContent = () => (
    <div className="flex flex-col h-full bg-white border-r border-slate-200">
      <div className="px-5 py-5 border-b border-slate-100 flex items-center justify-between">
        <Link to={isAdmin ? '/admin/dashboard' : '/dashboard'} className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-lg bg-navy-700 text-white flex items-center justify-center shadow-sm">
            <Sparkles className="w-5 h-5 text-cyan-300" />
          </div>
          <div>
            <div className="text-base font-bold text-slate-900 leading-tight">SkillBridge</div>
            <div className="text-[11px] font-medium text-slate-500">
              {isAdmin ? 'Admin Portal' : 'Student Portal'}
            </div>
          </div>
        </Link>
        <button
          type="button"
          onClick={() => setMobileOpen(false)}
          className="lg:hidden p-1.5 rounded-lg text-slate-500 hover:bg-slate-100"
          aria-label="Close navigation menu"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-navy-50 text-navy-700 font-semibold'
                    : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span className="truncate">{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

      <div className="p-4 border-t border-slate-100 space-y-3">
        <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
          <div className="text-xs font-semibold text-slate-900 truncate">{user?.full_name}</div>
          <div className="text-xs text-slate-500 truncate">{user?.email}</div>
          <div
            className={`mt-1.5 inline-flex items-center rounded-md px-2 py-0.5 text-[11px] font-semibold capitalize ${
              isAdmin ? 'bg-navy-700 text-white' : 'bg-indigo-50 text-indigo-700'
            }`}
          >
            {user?.role}
          </div>
        </div>
        <button
          type="button"
          onClick={handleLogout}
          className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-sm font-medium text-slate-600 hover:bg-slate-100 hover:text-slate-900 transition-colors"
        >
          <LogOut className="w-4 h-4" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-slate-50 flex">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-72 shrink-0 sticky top-0 h-screen">
        <SidebarContent />
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-slate-900/40" onClick={() => setMobileOpen(false)} />
          <div className="relative w-72 max-w-full h-full z-10">
            <SidebarContent />
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 bg-white/90 backdrop-blur border-b border-slate-200 px-4 sm:px-8 py-3.5 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-50"
              aria-label="Open navigation menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="min-w-0">
              <h1 className="text-lg sm:text-xl font-bold text-slate-900 truncate">{title}</h1>
              {subtitle && <p className="text-xs sm:text-sm text-slate-500 truncate">{subtitle}</p>}
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            {(isDemoDb || isDemoAi) && (
              <span
                title="Running in transparent local Demo Mode because external Supabase or AI API credentials are not configured."
                className="hidden sm:inline-flex items-center gap-1.5 rounded-full bg-amber-50 border border-amber-200 px-3 py-1 text-xs font-medium text-amber-800"
              >
                <span className="w-1.5 h-1.5 rounded-full bg-amber-500" />
                Demo Mode ({isDemoDb ? 'Local DB' : 'Supabase'} · {isDemoAi ? 'Simulated AI' : 'Live AI'})
              </span>
            )}
            {isAdmin ? (
              <Link to="/admin/analytics" className="btn-primary py-2 px-3 text-xs sm:text-sm">
                <BarChart3 className="w-4 h-4" />
                <span className="hidden sm:inline">Assessment Analytics</span>
              </Link>
            ) : (
              <Link to="/discovery" className="btn-primary py-2 px-3 text-xs sm:text-sm">
                <MessageSquareText className="w-4 h-4" />
                <span className="hidden sm:inline">AI Discovery</span>
              </Link>
            )}
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-8 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
