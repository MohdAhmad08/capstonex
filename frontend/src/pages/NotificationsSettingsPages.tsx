import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Bell, CheckCheck, KeyRound } from 'lucide-react';
import { apiRequest } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { NotificationItem } from '@/types';
import { formatDateTime } from '@/lib/utils';
import { Badge, Button, Card, EmptyState, LoadingSkeleton, SuccessBanner } from '@/components/ui/primitives';

export function NotificationsPage() {
  const queryClient = useQueryClient();
  const { data: items = [], isLoading } = useQuery({
    queryKey: ['notifications'],
    queryFn: () => apiRequest<NotificationItem[]>('/notifications'),
  });

  const markReadMutation = useMutation({
    mutationFn: (id: string) => apiRequest(`/notifications/${id}/read`, { method: 'PATCH' }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  });

  const readAllMutation = useMutation({
    mutationFn: () => apiRequest('/notifications/read-all', { method: 'POST' }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Notifications</h1>
          <p className="text-sm text-[#C0C0C0]">Real-time task assignments, milestone approvals, team invites, and mentor feedback alerts.</p>
        </div>
        <Button variant="secondary" size="sm" onClick={() => readAllMutation.mutate()} loading={readAllMutation.isPending}>
          <CheckCheck className="h-4 w-4" /> Mark All Read
        </Button>
      </div>

      {isLoading ? (
        <LoadingSkeleton rows={3} />
      ) : items.length === 0 ? (
        <EmptyState icon={Bell} title="No Notifications" description="You are all caught up." />
      ) : (
        <div className="space-y-2.5">
          {items.map((n) => (
            <Card key={n.id} className={`flex items-start justify-between gap-4 ${!n.is_read ? 'border-[#E10600]' : ''}`}>
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <Badge variant={n.is_read ? 'neutral' : 'red'}>{n.category}</Badge>
                  <span className="text-sm font-semibold">{n.title}</span>
                </div>
                <p className="text-sm text-[#C0C0C0]">{n.message}</p>
                <p className="text-xs text-[#C0C0C0]">{formatDateTime(n.created_at)}</p>
              </div>
              {!n.is_read && (
                <Button size="sm" variant="outline" onClick={() => markReadMutation.mutate(n.id)}>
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
  const { user } = useAuth();
  const [resetMsg, setResetMsg] = useState<string | null>(null);

  const resetMutation = useMutation({
    mutationFn: () =>
      apiRequest<{ message: string; dev_reset_token?: string }>('/auth/password-reset/request', {
        method: 'POST',
        body: JSON.stringify({ email: user?.email }),
      }),
    onSuccess: (res) => {
      setResetMsg(`${res.message}${res.dev_reset_token ? ` (Dev reset token issued: ${res.dev_reset_token.slice(0, 12)}...)` : ''}`);
    },
  });

  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-2xl font-bold">Account & Security Settings</h1>
        <p className="text-sm text-[#C0C0C0]">Review identity, RBAC role assignment, and session security controls.</p>
      </div>

      <SuccessBanner message={resetMsg} />

      <Card className="space-y-3">
        <h2 className="text-base font-semibold border-b border-[#555555] pb-2">Identity Details</h2>
        <div className="grid grid-cols-2 gap-3 text-sm">
          <span className="text-[#C0C0C0]">Full Name</span>
          <span className="font-medium">{user?.full_name}</span>
          <span className="text-[#C0C0C0]">Email</span>
          <span className="font-medium">{user?.email}</span>
          <span className="text-[#C0C0C0]">Role</span>
          <span><Badge variant="red">{user?.role}</Badge></span>
          <span className="text-[#C0C0C0]">Password Hashing</span>
          <span className="font-mono text-xs text-[#3DBB78]">Argon2id</span>
        </div>
      </Card>

      <Card className="space-y-3">
        <h2 className="text-base font-semibold">Password Reset Workflow</h2>
        <p className="text-sm text-[#C0C0C0]">Initiate a cryptographic token-based password reset (revokes all active refresh tokens upon confirmation).</p>
        <Button variant="secondary" onClick={() => resetMutation.mutate()} loading={resetMutation.isPending}>
          <KeyRound className="h-4 w-4" /> Request Password Reset Token
        </Button>
      </Card>
    </div>
  );
}
