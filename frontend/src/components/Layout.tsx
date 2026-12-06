import React, { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Bell, Menu, Sliders } from 'lucide-react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { apiRequest, getWsUrl } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { NotificationItem, Project } from '@/types';
import { cn } from '@/lib/utils';
import Sidebar from '@/components/Sidebar';

export function AppLayout({ children }: { children: React.ReactNode }) {
  const { user, logout, activeProjectId, setActiveProjectId } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const queryClient = useQueryClient();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [wsConnected, setWsConnected] = useState(false);

  const { data: projects = [], isSuccess: projectsLoaded } = useQuery({
    queryKey: ['projects', user?.id],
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
    if (!projectsLoaded) return;
    if (projects.length === 0) {
      if (activeProjectId) setActiveProjectId(null);
      return;
    }
    const stillValid = activeProjectId && projects.some((p) => p.id === activeProjectId);
    if (!stillValid) {
      const selected = projects.find((p) => p.is_selected) || projects[0];
      setActiveProjectId(selected.id);
    }
  }, [projects, projectsLoaded, activeProjectId, setActiveProjectId]);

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

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen bg-[#2A2A2A] text-[#F5F5F5] flex">
      <Sidebar
        activePath={location.pathname}
        userRole={user?.role}
        userName={user?.full_name}
        unreadNotifications={unreadNotifs.length}
        mobileOpen={sidebarOpen}
        onCloseMobile={() => setSidebarOpen(false)}
        onNavigate={(to) => navigate(to)}
        onLogout={handleLogout}
      />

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
