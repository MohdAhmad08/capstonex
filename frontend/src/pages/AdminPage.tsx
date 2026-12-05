import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ShieldCheck } from 'lucide-react';
import { apiRequest } from '@/api/client';
import type { User, UserRole } from '@/types';
import { formatDateTime } from '@/lib/utils';
import { Badge, Card, ErrorBanner, LoadingSkeleton, SuccessBanner, Tabs } from '@/components/ui/primitives';

interface AuditLogItem {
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
  const [tab, setTab] = useState('users');
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const { data: users = [], isLoading: loadingUsers } = useQuery({
    queryKey: ['admin-users'],
    queryFn: () => apiRequest<User[]>('/users'),
  });

  const { data: logs = [], isLoading: loadingLogs } = useQuery({
    queryKey: ['admin-audit-logs'],
    queryFn: () => apiRequest<AuditLogItem[]>('/admin/audit-logs'),
  });

  const { data: configs = [] } = useQuery({
    queryKey: ['admin-configs'],
    queryFn: () => apiRequest<Array<{ id: string; key: string; value: Record<string, unknown>; description?: string }>>('/admin/configs'),
  });

  const roleMutation = useMutation({
    mutationFn: ({ userId, role, isActive }: { userId: string; role: UserRole; isActive: boolean }) =>
      apiRequest(`/users/${userId}/role`, {
        method: 'PATCH',
        body: JSON.stringify({ role, is_active: isActive }),
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['admin-users'] });
      setMsg('User role/status updated.');
      setErr(null);
    },
    onError: (e) => setErr(e instanceof Error ? e.message : 'Role update failed'),
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2.5">
        <ShieldCheck className="h-6 w-6 text-[#E10600]" />
        <div>
          <h1 className="text-2xl font-bold">Admin Governance Console</h1>
          <p className="text-sm text-[#C0C0C0]">Manage user roles, platform configuration, and security audit logs.</p>
        </div>
      </div>

      <ErrorBanner message={err} />
      <SuccessBanner message={msg} />

      <Tabs
        active={tab}
        onChange={setTab}
        tabs={[
          { id: 'users', label: `Users (${users.length})` },
          { id: 'audit', label: `Audit Logs (${logs.length})` },
          { id: 'config', label: `Platform Config (${configs.length})` },
        ]}
      />

      {tab === 'users' && (
        <Card className="overflow-x-auto">
          {loadingUsers ? (
            <LoadingSkeleton rows={4} />
          ) : (
            <table className="w-full text-sm text-left">
              <thead className="border-b border-[#555555] text-xs uppercase text-[#C0C0C0]">
                <tr>
                  <th className="py-2 pr-4">Name</th>
                  <th className="py-2 px-3">Email</th>
                  <th className="py-2 px-3">Role</th>
                  <th className="py-2 px-3">Status</th>
                  <th className="py-2 pl-3">Created</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#555555]/50">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="py-2.5 pr-4 font-medium">{u.full_name}</td>
                    <td className="py-2.5 px-3 text-[#C0C0C0]">{u.email}</td>
                    <td className="py-2.5 px-3">
                      <select
                        aria-label={`Role for ${u.email}`}
                        value={u.role}
                        onChange={(e) => roleMutation.mutate({ userId: u.id, role: e.target.value as UserRole, isActive: u.is_active })}
                        className="rounded border border-[#555555] bg-[#2A2A2A] px-2 py-1 text-xs"
                      >
                        <option value="STUDENT">STUDENT</option>
                        <option value="TEAM_MEMBER">TEAM_MEMBER</option>
                        <option value="FACULTY">FACULTY</option>
                        <option value="MENTOR">MENTOR</option>
                        <option value="ADMIN">ADMIN</option>
                      </select>
                    </td>
                    <td className="py-2.5 px-3">
                      <button
                        type="button"
                        onClick={() => roleMutation.mutate({ userId: u.id, role: u.role, isActive: !u.is_active })}
                      >
                        <Badge variant={u.is_active ? 'success' : 'red'}>{u.is_active ? 'ACTIVE' : 'DISABLED'}</Badge>
                      </button>
                    </td>
                    <td className="py-2.5 pl-3 text-xs text-[#C0C0C0]">{formatDateTime(u.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Card>
      )}

      {tab === 'audit' && (
        <Card className="overflow-x-auto">
          {loadingLogs ? (
            <LoadingSkeleton rows={4} />
          ) : (
            <table className="w-full text-xs text-left">
              <thead className="border-b border-[#555555] uppercase text-[#C0C0C0]">
                <tr>
                  <th className="py-2 pr-3">Timestamp</th>
                  <th className="py-2 px-3">Action</th>
                  <th className="py-2 px-3">Resource</th>
                  <th className="py-2 px-3">Status</th>
                  <th className="py-2 pl-3">IP</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#555555]/50">
                {logs.map((l) => (
                  <tr key={l.id}>
                    <td className="py-2 pr-3 text-[#C0C0C0]">{formatDateTime(l.created_at)}</td>
                    <td className="py-2 px-3 font-mono text-[#F5F5F5]">{l.action}</td>
                    <td className="py-2 px-3 text-[#C0C0C0]">{l.resource_type}</td>
                    <td className="py-2 px-3"><Badge variant={l.status === 'success' ? 'success' : 'red'}>{l.status}</Badge></td>
                    <td className="py-2 pl-3 font-mono text-[#C0C0C0]">{l.ip_address || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Card>
      )}

      {tab === 'config' && (
        <div className="space-y-3">
          {configs.map((cfg) => (
            <Card key={cfg.id} className="space-y-2">
              <div className="flex justify-between items-center">
                <span className="font-mono text-sm font-semibold text-[#E10600]">{cfg.key}</span>
                <span className="text-xs text-[#C0C0C0]">{cfg.description}</span>
              </div>
              <pre className="rounded border border-[#555555] bg-[#2A2A2A] p-3 text-xs font-mono text-[#C0C0C0] overflow-x-auto">
                {JSON.stringify(cfg.value, null, 2)}
              </pre>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
