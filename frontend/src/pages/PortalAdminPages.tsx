import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Bell, CheckCheck, Settings, ShieldCheck } from 'lucide-react';
import { apiRequest } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { NotificationItem, User } from '@/types';
import { Badge, Button, Card, EmptyState, ErrorBanner, LoadingSkeleton, SuccessBanner } from '@/components/ui/primitives';
import { formatDateTime } from '@/lib/utils';

interface AuditLogRow {
  id: string;
  user_id?: string | null;
  action: string;
  resource_type: string;
  resource_id?: string | null;
  status: string;
  ip_address?: string | null;
  created_at: string;
}

export function AdminPage() {
  const queryClient = useQueryClient();
  const [err, setErr] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  const { data: users = [], isLoading: usersLoading } = useQuery({
    queryKey: ['admin-users'],
    queryFn: () => apiRequest<User[]>('/users'),
  });

  const { data: auditLogs = [] } = useQuery({
    queryKey: ['admin-audit-logs'],
    queryFn: () => apiRequest<AuditLogRow[]>('/admin/audit-logs?limit=40'),
  });

  const { data: configs = [] } = useQuery({
    queryKey: ['admin-configs'],
    queryFn: () => apiRequest<Array<{ id: string; key: string; value: Record<string, unknown>; description?: string }>>('/admin/configs'),
  });

  const roleMut = useMutation({
    mutationFn: ({ userId, role, isActive }: { userId: string; role: string; isActive: boolean }) =>
      apiRequest<User>(`/users/${userId}/role`, {
        method: 'PATCH',
        body: JSON.stringify({ role, is_active: isActive }),
      }),
    onSuccess: (u) => {
      setMsg(`Updated ${u.email} -> ${u.role}`);
      setErr(null);
      void queryClient.invalidateQueries({ queryKey: ['admin-users'] });
    },
    onError: (e) => setErr(e instanceof Error ? e.message : 'Failed to update user'),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <ShieldCheck className="h-6 w-6 text-[#E10600]" /> Admin Governance Console
        </h1>
        <p className="text-sm text-[#C0C0C0]">Manage user roles & account status, review platform configuration, and inspect immutable security audit logs.</p>
      </div>

      <ErrorBanner message={err} />
      <SuccessBanner message={msg} />

      <Card className="space-y-3 overflow-x-auto">
        <h2 className="text-base font-semibold">User & Role Management ({users.length})</h2>
        {usersLoading ? (
          <LoadingSkeleton rows={3} />
        ) : (
          <table className="w-full text-sm text-left">
            <thead className="border-b border-[#555555] text-xs uppercase text-[#C0C0C0]">
              <tr>
                <th className="py-2 pr-4">Name</th>
                <th className="py-2 px-3">Email</th>
                <th className="py-2 px-3">Role</th>
                <th className="py-2 px-3">Status</th>
                <th className="py-2 pl-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#555555]/50">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="py-2.5 pr-4 font-medium">{u.full_name}</td>
                  <td className="py-2.5 px-3 text-[#C0C0C0]">{u.email}</td>
                  <td className="py-2.5 px-3">
                    <select
                      value={u.role}
                      onChange={(e) => roleMut.mutate({ userId: u.id, role: e.target.value, isActive: u.is_active })}
                      className="rounded border border-[#555555] bg-[#2A2A2A] px-2 py-1 text-xs text-[#F5F5F5]"
                    >
                      <option value="STUDENT">STUDENT</option>
                      <option value="TEAM_MEMBER">TEAM_MEMBER</option>
                      <option value="FACULTY">FACULTY</option>
                      <option value="MENTOR">MENTOR</option>
                      <option value="ADMIN">ADMIN</option>
                    </select>
                  </td>
                  <td className="py-2.5 px-3">
                    <Badge variant={u.is_active ? 'success' : 'red'}>{u.is_active ? 'ACTIVE' : 'DISABLED'}</Badge>
                  </td>
                  <td className="py-2.5 pl-3">
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => roleMut.mutate({ userId: u.id, role: u.role, isActive: !u.is_active })}
                    >
                      {u.is_active ? 'Deactivate' : 'Activate'}
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <Card className="space-y-3">
          <h2 className="text-base font-semibold">Platform Configuration</h2>
          {configs.map((c) => (
            <div key={c.id} className="rounded border border-[#555555] bg-[#333333] p-3 text-xs space-y-1">
              <p className="font-mono text-[#E10600]">{c.key}</p>
              <p className="text-[#C0C0C0]">{c.description}</p>
              <pre className="overflow-x-auto bg-[#2A2A2A] p-2 rounded text-[#F5F5F5]">{JSON.stringify(c.value, null, 2)}</pre>
            </div>
          ))}
        </Card>

        <Card className="space-y-3">
          <h2 className="text-base font-semibold">Recent Security Audit Logs ({auditLogs.length})</h2>
          <div className="space-y-2 max-h-80 overflow-y-auto pr-1">
            {auditLogs.map((log) => (
              <div key={log.id} className="rounded border border-[#555555] bg-[#333333] p-2.5 text-xs flex justify-between gap-2">
                <div>
                  <span className="font-semibold text-[#F5F5F5]">{log.action}</span>{' '}
                  <span className="text-[#C0C0C0]">({log.resource_type})</span>
                  <p className="text-[#C0C0C0] mt-0.5">{formatDateTime(log.created_at)}</p>
                </div>
                <Badge variant={log.status === 'success' ? 'success' : 'red'}>{log.status}</Badge>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}

export function NotificationsPage() {
  const queryClient = useQueryClient();
  const { data: notifications = [], isLoading } = useQuery({
    queryKey: ['notifications'],
    queryFn: () => apiRequest<NotificationItem[]>('/notifications'),
  });

  const readOne = useMutation({
    mutationFn: (id: string) => apiRequest(`/notifications/${id}/read`, { method: 'PATCH' }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  });

  const readAll = useMutation({
    mutationFn: () => apiRequest('/notifications/read-all', { method: 'POST' }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Notifications</h1>
          <p className="text-sm text-[#C0C0C0]">Task assignments, milestone approvals, mentor feedback, and team alerts.</p>
        </div>
        <Button variant="secondary" size="sm" onClick={() => readAll.mutate()} loading={readAll.isPending}>
          <CheckCheck className="h-4 w-4" /> Mark All Read
        </Button>
      </div>

      {isLoading ? (
        <LoadingSkeleton rows={3} />
      ) : notifications.length === 0 ? (
        <EmptyState icon={Bell} title="All Caught Up" description="No notifications at the moment." />
      ) : (
        <div className="space-y-2.5">
          {notifications.map((n) => (
            <Card key={n.id} className={`flex items-start justify-between gap-4 ${n.is_read ? 'opacity-70' : 'border-[#E10600]'}`}>
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <Badge variant={n.is_read ? 'neutral' : 'red'}>{n.category}</Badge>
                  <span className="text-sm font-semibold">{n.title}</span>
                </div>
                <p className="text-sm text-[#C0C0C0]">{n.message}</p>
                <p className="text-xs text-[#C0C0C0]">{formatDateTime(n.created_at)}</p>
              </div>
              {!n.is_read && (
                <Button size="sm" variant="outline" onClick={() => readOne.mutate(n.id)}>
                  Mark Read
                </Button>
              )}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

export function SettingsPage() {
  const { user, refreshUser } = useAuth();
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2"><Settings className="h-5 w-5 text-[#E10600]" /> Workspace Settings</h1>
        <p className="text-sm text-[#C0C0C0]">Account session details, theme tokens, and security configuration.</p>
      </div>
      <Card className="space-y-3">
        <h2 className="text-base font-semibold">Account Session</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
          <div><span className="text-[#C0C0C0]">Name:</span> {user?.full_name}</div>
          <div><span className="text-[#C0C0C0]">Email:</span> {user?.email}</div>
          <div><span className="text-[#C0C0C0]">Role:</span> <Badge variant="red">{user?.role}</Badge></div>
          <div><span className="text-[#C0C0C0]">Last Login:</span> {formatDateTime(user?.last_login_at)}</div>
        </div>
        <Button variant="secondary" size="sm" onClick={() => void refreshUser()}>Refresh Session</Button>
      </Card>
      <Card className="space-y-2 text-xs text-[#C0C0C0]">
        <h2 className="text-base font-semibold text-[#F5F5F5]">Active Design System Tokens</h2>
        <p>Main Charcoal: <code className="font-mono text-[#F5F5F5]">#2A2A2A</code> · Silver: <code className="font-mono text-[#C0C0C0]">#C0C0C0</code> · Primary Red: <code className="font-mono text-[#E10600]">#E10600</code></p>
      </Card>
    </div>
  );
}
