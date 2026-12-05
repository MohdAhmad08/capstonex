import React, { useEffect, useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  Activity,
  Bell,
  Compass,
  FileSearch,
  GitBranch,
  GraduationCap,
  Kanban,
  Layers,
  LayoutDashboard,
  LifeBuoy,
  ListChecks,
  LogOut,
  Map,
  Menu,
  Scale,
  Settings,
  ShieldAlert,
  ShieldCheck,
  Sliders,
  UserCircle,
  Users,
  X,
} from 'lucide-react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { apiRequest, getWsUrl } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { NotificationItem, Project } from '@/types';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/primitives';

interface NavItem {
  to: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  roles?: string[];
}

const NAV_ITEMS: NavItem[] = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/profile', label: 'Student Profile', icon: UserCircle, roles: ['STUDENT', 'TEAM_MEMBER', 'ADMIN'] },
  { to: '/discovery', label: 'Project Discovery', icon: Compass, roles: ['STUDENT', 'ADMIN'] },
  { to: '/comparison', label: 'Compare Projects', icon: Scale, roles: ['STUDENT', 'ADMIN'] },
  { to: '/evidence', label: 'Evidence & Research', icon: FileSearch, roles: ['STUDENT', 'TEAM_MEMBER', 'FACULTY', 'MENTOR', 'ADMIN'] },
  { to: '/architecture', label: 'Architecture', icon: Layers, roles: ['STUDENT', 'TEAM_MEMBER', 'FACULTY', 'MENTOR', 'ADMIN'] },
  { to: '/mvp', label: 'MVP Scope', icon: ListChecks, roles: ['STUDENT', 'TEAM_MEMBER', 'ADMIN'] },
  { to: '/roadmap', label: 'Roadmap & Adaptive', icon: Map, roles: ['STUDENT', 'TEAM_MEMBER', 'FACULTY', 'MENTOR', 'ADMIN'] },
  { to: '/mentor-lab', label: 'Mentor Lab', icon: LifeBuoy, roles: ['STUDENT', 'TEAM_MEMBER', 'FACULTY', 'MENTOR', 'ADMIN'] },
  { to: '/team', label: 'Team Workspace', icon: Users, roles: ['STUDENT', 'TEAM_MEMBER', 'ADMIN'] },
  { to: '/kanban', label: 'Kanban Board', icon: Kanban, roles: ['STUDENT', 'TEAM_MEMBER', 'FACULTY', 'MENTOR', 'ADMIN'] },
  { to: '/github', label: 'GitHub Activity', icon: GitBranch, roles: ['STUDENT', 'TEAM_MEMBER', 'FACULTY', 'MENTOR', 'ADMIN'] },
  { to: '/security', label: 'Cybersecurity', icon: ShieldAlert, roles: ['STUDENT', 'TEAM_MEMBER', 'FACULTY', 'MENTOR', 'ADMIN'] },
  { to: '/risks', label: 'Risk Analytics', icon: Activity, roles: ['STUDENT', 'TEAM_MEMBER', 'FACULTY', 'MENTOR', 'ADMIN'] },
  { to: '/faculty', label: 'Faculty / Mentor', icon: GraduationCap, roles: ['FACULTY', 'MENTOR', 'ADMIN', 'STUDENT'] },
  { to: '/admin', label: 'Admin Console', icon: ShieldCheck, roles: ['ADMIN'] },
  { to: '/notifications', label: 'Notifications', icon: Bell },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export function AppLayout({ children }: { children: React.ReactNode }) {
  const { user, logout, activeProjectId, setActiveProjectId } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [wsConnected, setWsConnected] = useState(false);

  const { data: projects = [] } = useQuery({
    queryKey: ['projects'],
    queryFn: () => apiRequest<Project[]>('/projects'),
    enabled: !!user,
  });

  const { data: unreadNotifs = [] } = useQuery({
    queryKey: ['notifications', 'unread'],
    queryFn: () => apiRequest<NotificationItem[]>('/notifications?unread_only=true'),
    enabled: !!user,
    refetchInterval: 30000,
  });

  useEffect(() => {
    if (!activeProjectId && projects.length > 0) {
      const selected = projects.find((p) => p.is_selected) || projects[0];
      setActiveProjectId(selected.id);
    }
  }, [projects, activeProjectId, setActiveProjectId]);

  useEffect(() => {
    if (!activeProjectId || !user) return;
    let ws: WebSocket | null = null;
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
    let closedByUser = false;

    function connect() {
      try {
        ws = new WebSocket(getWsUrl(activeProjectId!));
        ws.onopen = () => setWsConnected(true);
        ws.onclose = () => {
          setWsConnected(false);
          if (!closedByUser) {
            reconnectTimer = setTimeout(connect, 5000);
          }
        };
        ws.onerror = () => setWsConnected(false);
        ws.onmessage = () => {
          void queryClient.invalidateQueries({ queryKey: ['tasks', activeProjectId] });
          void queryClient.invalidateQueries({ queryKey: ['milestones', activeProjectId] });
          void queryClient.invalidateQueries({ queryKey: ['feedback', activeProjectId] });
          void queryClient.invalidateQueries({ queryKey: ['mentor-requests'] });
          void queryClient.invalidateQueries({ queryKey: ['notifications'] });
        };
      } catch {
        setWsConnected(false);
      }
    }
    connect();
    return () => {
      closedByUser = true;
      if (reconnectTimer) clearTimeout(reconnectTimer);
      ws?.close();
    };
  }, [activeProjectId, user, queryClient]);

  const visibleNav = NAV_ITEMS.filter((item) => !item.roles || (user && item.roles.includes(user.role)));

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen bg-[#2A2A2A] text-[#F5F5F5] flex">
      {/* Sidebar */}
      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-40 w-64 bg-[#333333] border-r border-[#555555] flex flex-col transition-transform duration-200 lg:static lg:translate-x-0',
          sidebarOpen ? 'translate-x-0' : '-translate-x-full',
        )}
      >
        <div className="flex items-center justify-between px-5 py-4 border-b border-[#555555]">
          <Link to="/dashboard" className="flex items-center gap-2.5">
            <div className="h-8 w-8 rounded bg-[#E10600] flex items-center justify-center font-bold text-white text-sm">
              CX
            </div>
            <div>
              <span className="font-bold tracking-tight text-[#F5F5F5]">CAPSTONEX</span>
              <span className="ml-1 text-xs font-semibold text-[#E10600]">AI</span>
            </div>
          </Link>
          <button type="button" onClick={() => setSidebarOpen(false)} className="lg:hidden text-[#C0C0C0]">
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {visibleNav.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  cn(
                    'flex items-center justify-between rounded-md px-3 py-2 text-sm font-medium transition-colors',
                    isActive
                      ? 'bg-[#E10600] text-white'
                      : 'text-[#C0C0C0] hover:bg-[#414141] hover:text-[#F5F5F5]',
                  )
                }
              >
                <span className="flex items-center gap-2.5">
                  <Icon className="h-4 w-4 shrink-0" />
                  <span>{item.label}</span>
                </span>
                {item.to === '/notifications' && unreadNotifs.length > 0 && (
                  <span className="rounded-full bg-[#E10600] px-1.5 py-0.5 text-[10px] font-bold text-white border border-white/20">
                    {unreadNotifs.length}
                  </span>
                )}
              </NavLink>
            );
          })}
        </nav>

        <div className="border-t border-[#555555] p-4 space-y-3">
          <div className="flex items-center justify-between text-xs">
            <span className="text-[#C0C0C0] truncate">{user?.full_name}</span>
            <Badge variant="silver">{user?.role}</Badge>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="flex w-full items-center gap-2 rounded-md border border-[#555555] bg-[#383838] px-3 py-2 text-xs font-medium text-[#C0C0C0] hover:bg-[#414141] hover:text-white"
          >
            <LogOut className="h-3.5 w-3.5" /> Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 flex flex-wrap items-center justify-between gap-3 border-b border-[#555555] bg-[#333333]/95 backdrop-blur px-5 py-3">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden rounded p-1.5 text-[#C0C0C0] hover:bg-[#414141]"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="flex items-center gap-2">
              <Sliders className="h-4 w-4 text-[#C0C0C0]" />
              <label htmlFor="active-project-select" className="text-xs font-medium text-[#C0C0C0] hidden sm:inline">
                Active Capstone:
              </label>
              <select
                id="active-project-select"
                value={activeProjectId || ''}
                onChange={(e) => setActiveProjectId(e.target.value || null)}
                className="max-w-[260px] rounded border border-[#555555] bg-[#2A2A2A] px-2.5 py-1.5 text-xs text-[#F5F5F5] focus:border-[#E10600] focus:outline-none"
              >
                <option value="">No project selected</option>
                {projects.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.is_selected ? '★ ' : ''}
                    {p.title}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <span className="flex items-center gap-1.5 text-xs text-[#C0C0C0]">
              <span
                className={cn(
                  'h-2 w-2 rounded-full',
                  wsConnected ? 'bg-[#3DBB78]' : 'bg-[#C0C0C0]/50',
                )}
              />
              {wsConnected ? 'Live Sync' : 'Polling'}
            </span>
            <Link
              to="/notifications"
              className="relative rounded-md border border-[#555555] bg-[#383838] p-2 text-[#C0C0C0] hover:text-white"
              aria-label="Notifications"
            >
              <Bell className="h-4 w-4" />
              {unreadNotifs.length > 0 && (
                <span className="absolute -right-1 -top-1 h-4 min-w-[16px] rounded-full bg-[#E10600] px-1 text-[10px] font-bold text-white flex items-center justify-center">
                  {unreadNotifs.length}
                </span>
              )}
            </Link>
          </div>
        </header>

        <main className="flex-1 p-5 md:p-7 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
